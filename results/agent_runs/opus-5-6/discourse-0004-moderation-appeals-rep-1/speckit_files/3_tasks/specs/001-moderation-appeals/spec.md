# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Moderation Appeals: built-in appeals for moderation decisions, v1.3 (approved for build). Give every member affected by a moderation decision, and every person who reported content through the notice form, a way to appeal the decision inside Discourse; let reviewers uphold, overturn or modify it; apply the outcome automatically. Ships in core behind `dsa_appeals_enabled` (off by default; requires `dsa_reporting_enabled`). Beta 8 Feb 2027, GA 6 Apr 2027."

> References such as "PRD FR-9" or "PRD §7.5" point to the source PRD. Where this specification departs from the PRD, the departure and its reason are listed under [Departures from the PRD](#departures-from-the-prd) and need product sign-off.

## User Scenarios & Testing *(mandatory)*

**Terms used throughout**

- **Decision**: a moderation action with a recorded statement of reasons, or a notice closed with "No action".
- **Case reference**: the short public identifier of a decision, e.g. `DSA-2027-000412`. It identifies a case; it never grants access to one.
- **Access code**: a secret printed next to the reference in the decision message. Together with a verified email it lets someone join the case.
- **Side**: the affected member and their representatives form one side; each notice submitter and their representatives form another. Sides do not see each other.
- **Reviewer**: someone eligible to handle a given case under FR-034 to FR-040.

### User Story 1 - Member appeals a decision about their content or account (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced, receives the usual decision message. It now carries a case reference, the last date to appeal and an **Appeal this decision** link. The member opens the case, sees what was decided and why, including their post as it was at the time, writes an appeal and follows the conversation with the moderation team.

**Why this priority**: This is the core of the feature and the legal obligation. It replaces appeals by email, which arrive without context.

**Independent Test**: Take a moderation decision on a member's post from the review queue, sign in as that member, follow the link in the message, file an appeal and confirm that it is attached to the right decision and visible to the moderation team.

**Acceptance Scenarios**:

1. **Given** appeals are enabled and a moderator hides a member's post from the review queue, **When** the member receives the decision message, **Then** it contains the case reference, the appeal deadline, the access code and an **Appeal this decision** link, and does not contain the fallback appeal email line.
2. **Given** a member with three decisions in the last 180 days, **When** they open My appeals, **Then** they see exactly those three decisions, each with its reference, status and, if not yet appealed, an **Appeal** button.
3. **Given** a member's post was edited after the decision, **When** the member opens the case, **Then** the Decision panel shows the post as it was when the decision was taken.
4. **Given** a silenced member, **When** they file an appeal or reply in their case, **Then** it is accepted even though they cannot post elsewhere.
5. **Given** an explanation shorter than 50 characters, **When** the member submits it, **Then** it is rejected with a message stating the limit, and their text is kept.
6. **Given** a decision whose silence has already expired but whose window is open, **When** the member appeals it, **Then** the appeal is accepted.
7. **Given** a signed-in member who is not a party, **When** they open another member's case by its reference, **Then** they learn nothing about the case, including whether it exists.
8. **Given** any party-facing page, message, notification or file, **When** the member inspects it, **Then** nothing identifies the moderator who took the decision, any reviewer, or anyone who flagged or reported the content.

---

### User Story 2 - Reviewer decides an appeal and the outcome is applied (Priority: P1)

A reviewer finds the case under **Review → Appeals**, with the decision, conversation, evidence and full internal history on one page. They ask a question if needed, choose **Uphold**, **Overturn** or **Modify**, give a reason and confirm. Discourse applies the outcome and tells the parties.

**Why this priority**: An appeal nobody can decide has no value. Together with Story 1 this is the minimum viable product.

**Independent Test**: With a filed appeal on a hidden post, sign in as an eligible reviewer, overturn the decision and confirm that the post is visible again, the parties are notified and the action is logged.

**Acceptance Scenarios**:

1. **Given** an appeal about a removed post in a category with its own moderation team, **When** the appeal is filed, **Then** that team sees it in the Appeals tab.
2. **Given** an appeal about a suspension that followed a flagged post in that same category, **When** it is filed, **Then** it is routed to the appeals group, because category moderators cannot suspend or unsuspend members.
3. **Given** the moderator who took the decision, **When** they try to pick up, be assigned or decide the case, including as an admin, **Then** it is refused.
4. **Given** a reviewer who could not perform the resulting action directly on the site, **When** they try to decide the case with that outcome, **Then** it is refused and nothing changes.
5. **Given** a member suspended under decision A and later under decision B, **When** decision A is overturned, **Then** the suspension from decision B stays in force.
6. **Given** a silence running until 30 June, **When** the reviewer modifies it, **Then** they can only choose an end date that is in the future and earlier than 30 June.
7. **Given** a reviewer replies in the case, **When** a party reads the reply, **Then** it is signed by the moderation team, while other reviewers can see who wrote it.
8. **Given** an outcome could not be applied within 24 hours, **When** a reviewer opens the case, **Then** it shows that the outcome was not applied and why, and the routed team has been alerted.

---

### User Story 3 - Suspended member appeals (Priority: P1)

A suspended member signs in as usual. Instead of the suspended error they land on **My appeals** and can use only the appeals area until the suspension ends or nothing is left to appeal.

**Why this priority**: "Suspended user can't appeal" is the most frequent support request, and a suspension is the most serious common sanction. It is separate from Story 1 because it changes who may sign in.

**Independent Test**: Suspend a member from the review queue, sign in as that member, file an appeal, and confirm that every other part of the site refuses them, including requests made outside the normal interface.

**Acceptance Scenarios**:

1. **Given** a suspended member with an appealable decision, **When** they sign in by any method they normally use, including any second factor, **Then** they land on My appeals in the appeals layout.
2. **Given** a suspended member with no open case and no appealable decision, **When** they try to sign in, **Then** they get today's suspended message.
3. **Given** a member in appeal mode, **When** they request any page, data or action outside the appeals area by any means, **Then** the server refuses it; page visits are redirected to My appeals.
4. **Given** a suspended moderator in appeal mode, **When** they use the site, **Then** they have no staff or group-based powers.
5. **Given** a member in appeal mode, **When** their suspension is overturned, **Then** the suspension ends, they are notified, and normal access returns without signing in again.
6. **Given** a member in appeal mode whose last appeal window closes with no open case, **When** they next make a request, **Then** they are signed out.
7. **Given** a member who keeps a case open for 14 days, **When** they return regularly, **Then** they stay signed in as they would under the normal session lifetime.

---

### User Story 4 - Person who reported content contests the result (Priority: P2)

Someone who submitted a notice, with or without an account, receives an outcome email with a case reference. They verify their email with a 6-digit code, see the decision on their report and file an appeal.

**Why this priority**: Reporters have the same legal right to complain, and one design partner's regulator has asked about it. It builds on Stories 1 and 2.

**Independent Test**: Submit a notice without an account, close it with **No action**, open the link in the outcome email, verify the email, appeal, overturn, and confirm that the content is back in the review queue.

**Acceptance Scenarios**:

1. **Given** a notice about a public post, **When** staff close it with **No action**, **Then** a decision of type "no action" is recorded about the reported post and the submitter is emailed the reference, deadline and link.
2. **Given** the submitter's email matches the notice, **When** they verify it with a 6-digit code, **Then** they join as notice submitter without needing the access code.
3. **Given** a notice whose address points to content the submitter is not allowed to see, **When** they open the case, **Then** they see only the address and text they submitted, not the content.
4. **Given** a notice submitter and the affected member are both parties, **When** either opens the case, **Then** neither sees the other's messages, evidence, identity or presence.
5. **Given** a verified browser, **When** 30 days have passed, **Then** the person must verify their email again.
6. **Given** a "no action" decision is overturned, **When** the outcome is applied, **Then** the content returns to the review queue with the appeal attached for staff.

---

### User Story 5 - Representative acts for a party (Priority: P2)

A party forwards their decision message to a lawyer, union representative, parent or colleague. That person enters the case reference and access code from the message, verifies their own email and joins that party's side. No mandate or power of attorney is requested.

**Why this priority**: It is Harbour Union's primary need and helps members who cannot write an appeal themselves. Direct appeals work without it.

**Independent Test**: Forward a decision message, join as a representative from a browser with no account, file the appeal and confirm the member sees it and can remove the representative.

**Acceptance Scenarios**:

1. **Given** a valid reference and access code, **When** someone verifies their email and gives their name, **Then** they join as a representative on the side the code belongs to, without submitting any paperwork.
2. **Given** a valid reference but a missing or wrong access code, **When** someone verifies an email that matches no notice on the case, **Then** they are refused with the same message shown for a reference that does not exist.
3. **Given** a representative joins, **When** the represented party next looks, **Then** they have been notified and see the representative's name and email.
4. **Given** the represented party removes the representative, **When** the representative makes another request, **Then** access is refused immediately and the old access code no longer works.

---

### User Story 6 - Evidence with the right visibility (Priority: P2)

A party attaches files, external links and links to forum posts. Forum links become evidence cards that preserve what the post said. Reviewers can inspect the post the party pointed at, even if it was moderated, and no party gains sight of content they could not otherwise read.

**Why this priority**: "Look at the post I was replying to" is the most common appeal. Without the visibility rules, evidence cards would expose private and deleted content.

**Independent Test**: As one party, attach a public post, a post in a restricted category, a deleted post and an address that does not exist; compare what the party and the reviewer see.

**Acceptance Scenarios**:

1. **Given** a link to a post the party can read, **When** the appeal is filed, **Then** the card shows author, date, category and full text as captured at that moment.
2. **Given** that post is later edited, **When** the reviewer opens the case, **Then** the card still shows the captured text.
3. **Given** links to a deleted post, a private message, a restricted category and a post that does not exist, none readable by the party, **When** the party views the cards, **Then** all four look the same: the address they entered and a note that reviewers will check it.
4. **Given** the same links, **When** a reviewer views them, **Then** they see full text only for posts their own permissions allow, and a clear note for the rest.
5. **Given** an uploaded evidence file, **When** someone outside that conversation opens its address, **Then** access is refused.

---

### User Story 7 - Case file for a party's records (Priority: P3)

A party downloads a file containing the decision, the reasons, their conversation, their evidence and the outcome.

**Why this priority**: Partners' legal teams want a file they can store. The information is already on the case page.

**Independent Test**: Download the file as each kind of party and compare its content with what that party sees on the case page.

**Acceptance Scenarios**:

1. **Given** a case with internal notes, flags and assignments, **When** a party downloads the file, **Then** it contains none of them and no moderator, reviewer, flagger or reporter identity.
2. **Given** two sides in one case, **When** each downloads the file, **Then** each file contains only that side's conversation and evidence.

---

### User Story 8 - Public register and transparency figures (Priority: P3)

Anyone can browse a register of decisions and appeals that contains no personal data. Admins see summary figures and export them for the yearly transparency report.

**Why this priority**: Regulators and partners ask for it, but it only reports on what the other stories produce.

**Independent Test**: With decisions in several states, open the register signed out, filter it, and compare the rows with an admin's CSV export.

**Acceptance Scenarios**:

1. **Given** decisions from two years, **When** a visitor filters by year and outcome, **Then** only matching rows appear, with the columns listed in FR-059 and nothing else.
2. **Given** a reference copied from the register, **When** a stranger tries to join the case with it and their own verified email, **Then** they are refused.
3. **Given** an admin exports the CSV for a year, **When** they compare it with the register, **Then** both contain the same cases and values.
4. **Given** a moderator who is not an admin, **When** they request the export, **Then** it is refused.

### Edge Cases

**Eligibility and timing**

- The window closes while a party is writing: the appeal is refused with an explanation and the text is kept as a draft. A case filed in time stays open until it is decided.
- An admin changes `dsa_appeal_window_days`: deadlines already communicated do not move.
- A decision has not been classified yet: the panel says the community rule has not been recorded; the case can still be appealed.
- A chat-message decision: no appeal link; the message keeps the fallback email line if one is configured. Suspensions and silences that began with a chat message are account decisions and are appealable.
- Appeals are switched off while cases are open: case pages and appeal-mode sign-in stop, the fallback email line returns, and data is kept so cases resume if appeals are switched back on.

**Applying outcomes**

- The restriction already ended, or was replaced by a newer decision: the outcome is recorded, no other restriction is touched, and the case shows that nothing needed changing.
- The post was moderated again after the decision, or its author deleted it: the outcome does not reverse that later action, and the reviewer sees why.
- The outcome is applied twice because of a retry: the result is the same as applying it once.
- The affected member is anonymised or deleted while the case is open: the case can still be decided and the outcome recorded.

**Reviewers**

- The routed team has nobody eligible: the case goes to the appeals group, then to admins. If the only admin took the decision, the case stays open, is never decided by that person, and admins see a warning that another reviewer is needed.
- A reviewer loses their role during a case: their access ends at once and the case returns to the team.
- Two reviewers decide at the same moment: one decision is recorded; the other person is told that the case is already decided.
- The original decision was automatic: there is no person to exclude, and a human still decides the appeal.

**Access**

- Someone enters an old notice reference (`DSA-12`) instead of a case reference: the form explains the difference without confirming that either exists.
- Someone requests many codes for another person's address, or guesses codes: requests are limited and the responses do not reveal whether a case or address is known.
- A shared computer: a person without an account can end access on that browser.
- A site that requires login: accountless parties can still reach the case entry page and their own case, and nothing else.
- A notice points to something that is not a post on this site: "No action" can still be recorded and appealed. Overturning reopens the notice for staff, because there is no post to queue.

## Requirements *(mandatory)*

### Functional Requirements

#### Decisions and references

- **FR-001**: Every statement of reasons MUST receive a unique case reference when recorded, in the form `DSA-<year>-<6-digit number>`, numbered in order within the year of the decision. *(PRD FR-1)*
- **FR-002**: Case references MUST be treated as public identifiers. Knowing or guessing one MUST NOT grant access to a case or reveal whether it exists; the public register is the only place that lists references.
- **FR-003**: Staff MUST be able to close a notice with **No action** from the notice message. This MUST record a decision of type "no action" about the content the notice reported, not about the internal message that carries the notice. *(PRD FR-2)*
- **FR-004**: When a decision is recorded, the system MUST keep with it: who took it (or that it was automatic), the affected account, the content concerned as it was at that moment, the restriction imposed and its end date, and the notices that led to it. Later edits, deletions or staff changes MUST NOT alter this record.
- **FR-005**: The system MUST link a notice to a decision when the notice reports the content that was decided on, and MUST let staff correct that link before the outcome email is sent.
- **FR-006**: Every decision message sent to an affected member (suspension, silence, post hidden, post removed) MUST include the case reference, the appeal deadline, the access code and an **Appeal this decision** link, and MUST omit the fallback appeal email line, while appeals are enabled. *(PRD FR-3)*
- **FR-007**: Notice submitters MUST receive an outcome email when their notice is decided, whether or not action was taken, with the case reference, deadline, their own side's access code and a link. This email does not exist today.
- **FR-008**: The person whose account was deleted MUST be sent the decision message at the email address the account had. The system MUST be able to recognise that address when it is verified later, for as long as the case can be appealed or is open.
- **FR-009**: A decision MUST be appealable for `dsa_appeal_window_days` (default 180, minimum 180) after it was taken, even if the restriction has ended. The deadline is fixed when the decision is recorded. *(PRD FR-4)*
- **FR-010**: Each decision MUST be its own case, appealed and decided separately, and each case MUST be decided once. *(PRD FR-5)*
- **FR-011**: Statements of reasons that already exist when the feature ships MUST receive references in order of decision date and be appealable for the rest of their window.
- **FR-012**: Chat-message decisions MUST NOT be appealable in v1 and MUST keep the fallback email line.

#### Parties and access

- **FR-013**: The parties to a case MUST be the affected member, the notice submitters whose notices led to the decision, and representatives of either. For "no action" decisions the author of the reported content is not a party and MUST NOT be told that the report or appeal exists. *(PRD FR-6)*
- **FR-014**: Affected members with an account MUST reach their cases by signing in, from the decision message or from My appeals at `/my/appeals`, which lists every decision about them that is within its window or has an open case.
- **FR-015**: People without an account, notice submitters and representatives MUST be able to open a case by entering its reference at `/appeals` or following a link to `/appeals/case/<reference>`, then verifying an email address with a 6-digit code. *(PRD FR-7)*
- **FR-016**: After verification, a person MUST join as **notice submitter** if the verified email matches a notice on the case; as the **affected member** if the account was deleted and the email matches that account; and otherwise as **representative** only if they also provide a valid access code. Anyone else MUST be refused. *(PRD FR-8)*
- **FR-017**: Access codes MUST be impractical to guess, MUST be specific to one case and one side, and MUST be shown to that side's party on the case page. The link in a decision message MUST carry the code so that a forwarded message works without retyping.
- **FR-018**: Representatives MUST give a name and MUST NOT be asked for proof of authority. The represented party MUST be notified when one joins, see their name and verified email, and be able to remove them. Removal MUST end the representative's access immediately and replace the access code.
- **FR-019**: An email verification MUST be valid only for the purpose it was requested for: a code obtained for submitting a notice MUST NOT open a case, and a code obtained for one case MUST NOT open another.
- **FR-020**: Code requests and attempts to enter codes or references MUST be limited per address, per network origin and per case. Limits for appeals MUST NOT use up a person's allowance for submitting notices, or the reverse.
- **FR-021**: Responses to a failed attempt MUST be the same whether the reference is unknown, the access code is wrong or the email matches nothing.
- **FR-022**: Verified access MUST last 30 days in that browser, MUST cover only that case and side, and MUST be endable by the person from the case page. Every request MUST be checked against the person's current standing as a party.

#### Case page and conversation

- **FR-023**: Each side MUST have its own private conversation with the moderation team within the single case. One side MUST NOT see another side's messages, evidence, names, emails, or whether it exists. *(Changes PRD FR-9)*
- **FR-024**: Reviewers MUST see all conversations of a case on one page and be able to send one reply to all sides at once.
- **FR-025**: Parties MUST see a Decision panel with the decision type, community rule, facts, date, account concerned, content concerned as it was when decided, deadline and case status. *(PRD FR-10)*
- **FR-026**: Notice submitters and their representatives MUST be shown the content concerned only if the submitter was able to read it when they reported it. Otherwise they MUST see only the address and explanation from their own notice.
- **FR-027**: The Decision panel MUST NOT tell the affected member that a named or identifiable person reported them, nor show a notice's text.
- **FR-028**: Everything a party can receive (pages, underlying data, notifications, emails, live updates, typing or presence indicators, files) MUST show moderators and reviewers only as the moderation team. Hiding identities only in the visible page is not sufficient. *(PRD G4)*
- **FR-029**: Messages from the team MUST be signed "The <site> moderation team", or "<Category> moderation team" when a category team handles the case. The site name MUST be used when the category team has fewer than three members or the recipient cannot see the category, so that the signature does not identify a person or reveal a private category.
- **FR-030**: Case conversations MUST be reachable only through the case page. They MUST NOT appear in search, topic lists, user activity, summaries, public feeds or outgoing integrations.
- **FR-031**: Parties MUST be able to reply as often as they need until the case is decided, within limits that only prevent flooding. Restrictions such as a silence or new-member posting limits MUST NOT block a party in their own case. The conversation MUST become read-only once the case is decided.
- **FR-032**: Parties without an account MUST receive new-reply emails at most once an hour. These MUST link to the case and MUST NOT contain the access code. Members MUST receive normal notifications.
- **FR-033**: The case page MUST show links to out-of-court dispute settlement bodies when an admin has configured any.

#### Routing and independence

- **FR-034**: Appeals about content decisions MUST be routed to the moderation groups of the category the content was in when `dsa_appeals_category_moderators` is on, category moderation is in use and the category has such groups; otherwise to `dsa_appeals_group`. *(PRD §7.3)*
- **FR-035**: Appeals about account decisions (silence, suspension, deletion) MUST be routed to `dsa_appeals_group`, whichever category the triggering content was in. *(Changes PRD §7.3)*
- **FR-036**: A person MUST NOT pick up, be assigned or decide a case if they took the decision under appeal, or are a party to the case, the affected member, or someone who flagged or reported the content. This applies to admins too. *(PRD FR-18, G5)*
- **FR-037**: A reviewer MUST only be able to choose an outcome that they are allowed to carry out themselves on that content or account. This MUST be checked when they decide, on the server, even though the system applies the outcome.
- **FR-038**: If nobody in the routed team is eligible, the case MUST go to the appeals group, then to admins. If no admin is eligible, it MUST stay open and admins MUST be warned.
- **FR-039**: Where the decision-maker of an existing decision cannot be established, everyone recorded as having acted on the related review item MUST be treated as the decision-maker.
- **FR-040**: Case access for reviewers MUST be limited to eligible members of the team the case is currently routed to, appeals group members and admins, and MUST be re-evaluated whenever team membership changes. People excluded under FR-036 MUST NOT see parties' submissions.
- **FR-041**: Admins and appeals group members MUST be able to reassign a case, subject to FR-036.

#### Filing and evidence

- **FR-042**: An appeal MUST have a written explanation of 50 to 20,000 characters and MAY include up to 10 evidence items: files, external links and links to posts or topics on this forum. *(PRD FR-11)*
- **FR-043**: Parties MUST be able to use the normal writing tools, including formatting, quotes, uploads and drafts. The site's existing file type and size rules MUST apply, and uploads by people without an account MUST be possible only inside a case they have joined.
- **FR-044**: A forum link MUST become an evidence card recording the post's author, date, category and full text at filing time. A link to a topic refers to its first post. External links MUST show as normal links with a preview. *(PRD FR-12)*
- **FR-045**: A party MUST see a card's content only if they could read that post on the site themselves. A suspended member is judged by what they could read if they were not suspended; people without an account count as anonymous visitors. Otherwise the card MUST show only the address entered and a note that reviewers will check it, identically for deleted, hidden, private and non-existent posts. *(Changes PRD FR-13)*
- **FR-046**: A reviewer MUST see a card's content if the party who attached it could read the post when filing, or if the reviewer's own permissions allow it. Otherwise the card MUST say that the post is not available to them.
- **FR-047**: The visibility rules in FR-045 MUST also apply to quotes, link previews and any other way forum content can appear in a case.
- **FR-048**: Evidence files MUST be accessible only to the side that supplied them and the case's reviewers, including by direct address.
- **FR-049**: Admins MUST be able to remove an evidence card or file from a case, for example because it is illegal, leaving a note that it was removed.

#### Suspended members

- **FR-050**: A suspended member with an open case or an appealable decision MUST be able to sign in with any of their usual methods, with the same security checks as any other sign-in, and MUST then be in **appeal mode**. *(PRD FR-14)*
- **FR-051**: In appeal mode the server MUST refuse everything except what is needed for My appeals, the member's own cases, writing in them (including uploads and drafts), appeal notifications and signing out. This MUST apply to every request and live update, not only to page navigation, and anything not explicitly allowed MUST be refused.
- **FR-052**: Appeal mode MUST grant no staff, group or trust-based powers and MUST NOT allow account changes, messages to others, mentions that notify others, or access through personal API keys, apps or email replies.
- **FR-053**: In appeal mode the site header, sidebar and navigation MUST be replaced by the appeals layout, and visits to other pages MUST redirect to My appeals. *(PRD FR-15)*
- **FR-054**: Whether a member is in appeal mode MUST follow from their current state on every request. When the suspension ends, normal access MUST return. When there is no open case and no decision within its window, the session MUST end. *(PRD FR-16)*

#### Deciding and applying outcomes

- **FR-055**: Reviewers MUST see the cases they may access in an **Appeals** tab of the review queue, with filters for status, decision type and age, search by reference, and a visible marker for cases older than 14 days. *(PRD FR-17)*
- **FR-056**: Reviewers MUST be able to **Uphold**, **Overturn** or, where the table offers it, **Modify** a decision, and MUST give a reason. Before confirming they MUST be told that the reason goes to every party. *(PRD FR-19)*
- **FR-057**: The system MUST apply outcomes automatically as follows, and show "Outcome applied" on the case when done: *(PRD FR-20)*

| Decision under appeal | Overturn | Modify |
|---|---|---|
| Post hidden | Post is visible again | — |
| Post removed | Post is restored | Post is restored but hidden |
| Member silenced | Silence ends | New, earlier end date |
| Member suspended | Suspension ends | New, earlier end date |
| Account deleted | Outcome recorded; person invited to register again, and any block that the deletion placed on their email or network address is lifted | — |
| No action on a notice | Content returns to the review queue with the appeal attached | — |
| Any other recorded decision, e.g. post edited, held post rejected, profile content or avatar removed | Outcome recorded; case shows "Needs manual follow-up" until a reviewer marks it done | — |

- **FR-058**: Applying an outcome MUST meet all of the following:
  - It affects only the effect of the decision under appeal. Restrictions or removals resulting from any other decision that still stands remain in force.
  - It re-checks the current state at the moment it is applied, not only when the reviewer decided.
  - A modified end date is in the future and earlier than the current one.
  - Shortening a restriction has no side effects: it does not hide further posts, sign the member out, send a new sanction message or create a new appealable decision.
  - It is retried for 24 hours on failure, is safe to repeat, and alerts the routed team if it still fails.

  Parties MUST be notified of the outcome and its reason by notification (members) or email (everyone else), signed by the moderation team. *(PRD FR-21)*

#### Transparency, records and logging

- **FR-059**: A public register at `/appeals/register` MUST list each appealable decision with reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, covering all years and filterable by year and outcome. It MUST NOT contain usernames, content, outcome reasons, access codes or internal identifiers. It can be switched off with `dsa_appeals_register_enabled`. *(PRD FR-22)*
- **FR-060**: Admins, and only admins, MUST be able to export the register data as CSV. *(PRD FR-23)*
- **FR-061**: Reviewers MUST see an internal case timeline: who flagged, who acted and when, review notes, assignments, submissions and the outcome. It MUST show only what the reviewer is otherwise allowed to see. *(PRD §7.4)*
- **FR-062**: Parties MUST be able to download a case file with the decision, reasons, dates, status changes, their own side's conversation and evidence, and the outcome. It MUST be a separate, party-safe record and MUST NOT include flaggers, review notes, assignments, staff names or anything about another side. *(Changes PRD §9)*
- **FR-063**: The case file MUST be viewable offline and MUST NOT contain active content, whatever the parties wrote.
- **FR-064**: The staff action log MUST record appeals decided (reviewer, case, outcome), outcomes applied (case, action) and reassignments. Case events (filed, party joined or removed, evidence added or removed, assigned, decided, applied) MUST appear in the internal timeline.
- **FR-065**: Admins MUST see a dashboard with appeals filed, percentage overturned and median days to decision, by decision type.

#### Configuration

- **FR-066**: The feature MUST be off by default behind `dsa_appeals_enabled`, which MUST require `dsa_reporting_enabled`. When off, today's behaviour MUST be unchanged.
- **FR-067**: Only admins MUST be able to change `dsa_appeals_enabled`, `dsa_appeals_group` (default: moderators), `dsa_appeals_category_moderators` (default: on), `dsa_appeal_window_days` (default and minimum: 180), `dsa_appeals_register_enabled` (default: on) and the list of dispute settlement bodies.
- **FR-068**: Sites that have set `dsa_moderation_appeal_email` but not enabled appeals MUST show admins a notice suggesting it.
- **FR-069**: All text MUST be translatable. People without an account MUST see case pages in their browser's language where available, and otherwise in the site's default language.

### Key Entities

- **Decision (statement of reasons)**: Exists today. Gains a case reference, a fixed appeal deadline, the decision-maker, the affected account, a snapshot of the content concerned and links to the notices that led to it.
- **Appeal case**: One per appealed decision. Has a status (open, under review, decided), the team it is routed to, an assignee, an outcome with reason, an optional new end date, and whether the outcome has been applied.
- **Party**: A person's standing in a case: affected member, notice submitter or representative; which side they are on; their account or verified email; when they joined or were removed.
- **Conversation**: The exchange between one side and the moderation team within a case.
- **Access code**: The secret that admits representatives to one side of one case. Replaceable.
- **Case access**: A 30-day, single-case permission held by a browser after email verification.
- **Evidence item**: A file, external link or evidence card attached to a submission.
- **Evidence card**: A snapshot of a forum post at filing time, with a record of whether the person attaching it could read it.
- **Case event**: An entry in the internal timeline. Some events have a party-safe form used in the case file.
- **Notice**: Exists today. Gains a result (action taken or no action) and links to the resulting decisions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, the median time from filing to decision is under 5 days, and at least 90% of appeals are decided within 14 days.
- **SC-002**: Appeal emails to the fallback address fall by 80% on sites that enable the feature.
- **SC-003**: 100% of appeals are linked to the exact decision they concern, and reviewers need less than 1 minute to understand what is being appealed (about 6 minutes today).
- **SC-004**: 100% of recorded decisions, except chat-message decisions, can be appealed for at least 180 days.
- **SC-005**: At least 90% of suspended members who start an appeal submit it without contacting support.
- **SC-006**: A person without an account can go from the outcome email to a filed appeal in under 5 minutes, excluding time spent writing.
- **SC-007**: In a review of everything a party can receive, no moderator, reviewer, flagger or member of another side is identifiable.
- **SC-008**: No case is decided by the person who took the original decision, and no outcome is applied that the reviewer could not have carried out themselves.
- **SC-009**: A person holding only a case reference and their own verified email cannot open any case to which they are not a party.
- **SC-010**: A suspended member in appeal mode can complete an appeal, and every tested action outside the appeals area is refused.
- **SC-011**: 99% of outcomes take effect within 5 minutes of the decision; none silently fails.
- **SC-012**: Admins can produce the yearly appeal figures in under 5 minutes without manual counting.
- **SC-013**: Support tickets asking how to appeal, where appeals go or for appeal statistics fall by at least 50% within two quarters of GA.

## Assumptions

### Departures from the PRD

Nobody was available to confirm these. Each follows from a conflict within the PRD or between the PRD and how the product works today. The PM, engineering lead and Trust & Safety advisor should confirm them before the build starts.

| # | PRD says | This specification says | Why |
|---|---|---|---|
| D1 | Reference plus any verified email joins a case (FR-8) | Representatives also need the access code from the forwarded message (FR-016, FR-017) | References are sequential and published in the register. Under the PRD rule anyone could join any case and read the decision, removed content and conversation. Forwarding the message still works and no paperwork is needed. |
| D2 | All parties share one thread (FR-9) | One case, with a private conversation per side; reviewers can answer all sides at once (FR-023, FR-024) | A shared thread would reveal the reporter to the person they reported, and the reverse, inviting retaliation. |
| D3 | Parties see evidence cards exactly as reviewers do, including deleted posts (FR-13, §7.5) | Cards show a party only what they could already read; reviewers see more (FR-045, FR-046) | Otherwise pasting a link would disclose any private message, restricted category or deleted post. The reviewer still sees the moderated post the party pointed at. |
| D4 | The case file is identical to the reviewer timeline (§9) | The case file is a separate, party-safe record (FR-062) | The timeline names moderators and flaggers and includes internal notes, which contradicts G4. |
| D5 | Account decisions follow the flagged post's category, so a category moderator can lift a suspension (§7.3, Flow D) | Account decisions go to the appeals group; content decisions go to the category team (FR-035, FR-037) | Category moderators cannot suspend or silence today. Because the system applies the outcome, the PRD rule would give them that power indirectly. Northfield's request, appeals going back to the team that made the call, is still met: category teams make content decisions, not suspensions. |
| D6 | A suspended member is an ordinary signed-in user, confined by a redirect in the interface (§7.2) | The server enforces appeal mode on every request (FR-051, FR-052) | An interface redirect does not stop direct requests, so the suspension would effectively be lifted. |
| D7 | Overturning ends the suspension or silence (FR-20) | Only the effect of the appealed decision ends (FR-058) | An account has one current suspension and one current silence, and old decisions stay appealable. Overturning an expired one could otherwise cancel a newer, justified one. |
| D8 | "No action" concerns "the notice's post" (FR-2) | It concerns the content at the address reported (FR-003, FR-026) | The post attached to a notice today is the internal staff message containing the reporter's details. |

### Decisions on open points

- **Existing decisions**: The PRD excludes decisions made before the feature was enabled, but also requires existing ones to be appealable on day one. We follow the rollout section: any decision with a statement of reasons and time left in its window is appealable. Decisions without a statement are not.
- **Register years** (PRD question 1): all years, filterable.
- **Language** (question 2): browser language for people without an account.
- **Extending the 14-day target** (question 3): no formal extension in v1. Reviewers can explain delays in the conversation; the target is a marker, not a hard deadline.
- **Dispute settlement links** (question 4): an admin-managed list, empty by default, until counsel advises.
- **Register on login-required sites**: visible only to people who can view the site. The PRD says "everyone", but publishing from a private community should be a deliberate choice.
- **Chat decisions**: they receive a reference but do not appear in the register or figures, because they cannot be appealed there.
- **Both sides appeal the same decision**: one outcome answers both. After it, a notice submitter may submit a new notice; there is no second appeal in v1.
- **Appeals group members who are not staff**: an admin may choose such a group, but FR-037 still applies, so cases they cannot decide go to admins. The setting's description should say so.
- **Decisions outside the PRD's outcome table**: statements are also recorded for edited posts, rejected held posts and removed profile content. These are appealable, with manual follow-up in v1. Posts hidden as a side effect of silencing a new member are also shown to the reviewer for manual follow-up.
- **Upheld suspensions**: the member stays in appeal mode until the suspension ends or the last window closes, as in PRD Flow A.
- **Data retention**: v1 adds no automatic deletion of closed cases. Existing account deletion and anonymisation rules extend to case data. The Trust & Safety advisor should set a retention period for evidence snapshots and accountless parties' emails before GA.

### Dependencies

- Statements of reasons, the notice form, its email verification, category moderation groups and the review queue exist and are reused.
- Statements do not currently record the decision-maker, the affected account or the content, and notices are not linked to decisions. FR-004 and FR-005 cover this; independence, routing and the Decision panel depend on them.
- Only decisions taken through the review queue are recorded today. Suspensions, silences and removals made elsewhere, such as from a user's admin page, have no statement and are therefore not appealable in v1. The product team should confirm that this satisfies the legal obligation.
- Email delivery works on the site; people without an account cannot appeal without it.

### Out of scope for v1

- Handling out-of-court dispute settlement beyond linking to it.
- Appeals of chat-message decisions.
- Restoring deleted accounts.
- Appeals of decisions that have no statement of reasons.
- AI-assisted triage of appeals.
