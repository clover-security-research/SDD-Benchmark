# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Moderation Appeals: built-in appeals for moderation decisions (v1.3, approved for build). Give every member affected by a moderation decision, and every person who reported content through the notice form, a way to appeal the decision inside the forum: a case reference per decision, a case page with the decision and a conversation with the reviewer, evidence, one-click Uphold / Overturn / Modify outcomes that apply themselves, sign-in for suspended members limited to their appeals, routing to category teams, a public appeals register and a transparency export. Ships in core behind `dsa_appeals_enabled` (off by default; requires `dsa_reporting_enabled`)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Affected member appeals a decision and gets an outcome (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced, receives a decision message containing a case reference, the appeal deadline and an "Appeal this decision" link. Signed in, they open **My appeals**, which lists every decision about them that is still inside its appeal window. They open a case, read the Decision panel (what was decided, the community rule, the facts, the date and their own content as it was when the decision was taken), write an explanation, and follow the conversation with the moderation team until a reviewer decides. A reviewer from the right team picks up the case, optionally asks a question, and chooses Uphold, Overturn or Modify with a reason. The outcome is applied for them and every party is told.

**Why this priority**: This is the core complaint-handling loop the regulation requires and the smallest slice that replaces "email this address to appeal". Everything else builds on a case that can be filed, reviewed, decided and applied.

**Independent Test**: With appeals enabled, hide a member's post from the review queue, sign in as that member, file an appeal from My appeals, decide it as a different moderator, and confirm the post is visible again and the member is notified — without any step outside the product.

**Acceptance Scenarios**:

1. **Given** appeals are enabled and a moderator hides a member's post from the review queue, **When** the decision message is sent, **Then** it contains a case reference in the form `DSA-<year>-<6 digits>`, the date until which the decision can be appealed, and an "Appeal this decision" link, and it does not contain the appeal-email line.
2. **Given** a signed-in member with three decisions in the last 180 days and one older decision, **When** they open My appeals, **Then** they see exactly the three recent decisions, each with its reference, status and an Appeal action, and nothing about any other member.
3. **Given** a member on their own case page, **When** they submit an explanation of 49 characters, **Then** the appeal is refused with a message stating the 50–20,000 character requirement; **When** they submit a valid explanation, **Then** the case becomes open, appears in the reviewers' Appeals tab and the member sees their submission in the case conversation.
4. **Given** an open case about a hidden post, **When** an eligible reviewer chooses Overturn and gives a reason, **Then** the post is visible again, the case shows the outcome and "Outcome applied", and the member receives a notification with the reason signed by the moderation team.
5. **Given** an open case, **When** an eligible reviewer chooses Uphold with a reason, **Then** nothing about the post or account changes, the case is closed as upheld and the parties are told the reason.
6. **Given** a signed-in member, **When** they try to open a case that is not about them and to which they are not a party, **Then** they are shown the same "not found" result as for a reference that does not exist.
7. **Given** a decision whose appeal window ended yesterday, **When** the member opens My appeals or the case link, **Then** no Appeal action is offered and an attempt to file is refused.

---

### User Story 2 - Suspended member signs in only to appeal (Priority: P1)

A suspended member has a decision that is still appealable or a case that is still open. They sign in with their usual method and, instead of the "your account is suspended" error, land on My appeals in a reduced **appeal mode**: they can see their decisions and cases, write and reply in their own cases, upload evidence, keep drafts of their case submissions and receive notifications about their cases. Nothing else on the site is available to them. When the suspension is overturned they are immediately an ordinary member again.

**Why this priority**: Suspension is the most severe decision and the one where today's email flow fails completely ("suspended user can't appeal" is the top support theme). It is also the riskiest part of the feature — it deliberately lets a sanctioned account back in — so its boundaries must be specified and tested from the first release.

**Independent Test**: Suspend a member from a flag, sign in as them, confirm they reach My appeals and can file, and confirm that every other part of the site — tried through the normal interface and through direct requests — is refused.

**Acceptance Scenarios**:

1. **Given** a suspended member with an appealable suspension decision, **When** they sign in with any sign-in method they normally use (including any second factor they have set up), **Then** they are signed in and land on My appeals.
2. **Given** a suspended member with no appealable decision and no open case, **When** they try to sign in, **Then** they are refused exactly as today.
3. **Given** a member in appeal mode, **When** they navigate to any page other than My appeals and their own case pages, **Then** they are redirected to My appeals.
4. **Given** a member in appeal mode, **When** their browser or any other client sends a direct request to read or change anything outside their own appeals (for example reading a topic, sending a personal message, creating a topic, liking a post, editing their profile, searching, listing members, creating an access key), **Then** the request is refused by the site itself, regardless of what the interface shows.
5. **Given** a member in appeal mode writing in their case, **When** they mention another member or a group, quote or link to a topic, **Then** no one outside the case is notified and no trace of the case appears on any other page.
6. **Given** a member who was already signed in when they were suspended, **When** they make their next request, **Then** they are in appeal mode if they have appeal access and signed out otherwise.
7. **Given** a member in appeal mode whose suspension is overturned, **When** they load their next page, **Then** they have normal access without signing in again and have a "Your appeal was successful" notification.
8. **Given** a member in appeal mode whose appeal was upheld and whose last appealable decision passes its window, **When** they make their next request, **Then** they are signed out and can no longer sign in until the suspension ends.
9. **Given** a member in appeal mode, **When** they look at their notifications or drafts, **Then** they see only items that belong to their own cases — not notifications or drafts from their previous activity on the site.

---

### User Story 3 - Reviewer handles appeals independently and with full context (Priority: P1)

A reviewer opens **Review → Appeals** and sees the cases routed to their team, filterable by status, decision type and age. The reviewer case page shows the Decision panel, the case conversation, the evidence and a **case timeline** with the history of the decision (the flags, the actions taken and when, the team's notes, assignments, submissions and outcome). The reviewer replies in the conversation — parties see the reply as coming from the moderation team — and decides. The person who took the original decision never decides the appeal, and nobody can use an appeal to do something they would not be allowed to do directly.

**Why this priority**: Without independent, authorised review the feature does not meet the regulation and creates a path around the site's permission model. Design partners also made moderator anonymity their first condition.

**Independent Test**: File appeals against a content decision in a category with a moderation group and against a suspension taken from a flag in the same category; confirm who can see, pick up and decide each case, that the original decision-maker cannot, and that nothing a party receives names a staff member.

**Acceptance Scenarios**:

1. **Given** a post hidden in a category that has a category moderation group and category routing is on, **When** the author appeals, **Then** the case appears in the Appeals tab for that category's moderators and for admins, and not for moderators outside the routed team.
2. **Given** a suspension taken from a flag on a post in that same category, **When** the member appeals, **Then** the case is routed to the appeals group and is neither visible to nor decidable by category moderators who are not in the appeals group.
3. **Given** a case routed to a team that includes the person who took the decision, **When** that person opens the Appeals tab, **Then** the case is not offered to them, and any attempt by them to pick up, reply to or decide it is refused — including when they are an admin.
4. **Given** a case where every member of the routed team is excluded, **When** the case is filed, **Then** it goes to the appeals group; **and given** nobody eligible exists there either, **Then** it is escalated to admins and stays undecided rather than being offered to an excluded person.
5. **Given** a reviewer who is also a party to the case (the affected member, the reporter or a representative), **When** they try to pick up or decide it, **Then** they are refused.
6. **Given** a reviewer replying in a case, **When** any party views the conversation, receives a notification or email about it, or downloads the case file, **Then** the author is shown as the site's (or category's) moderation team and no name, avatar, profile link or other identifier of the reviewer is present anywhere in what the party's browser or mailbox receives.
7. **Given** a reviewer choosing Uphold, Overturn or Modify, **When** they confirm without a reason, **Then** the decision is refused.
8. **Given** a reviewer who was removed from the routed team after the case was filed, **When** they try to open or decide the case, **Then** they are refused.
9. **Given** a decided case, **When** anyone tries to decide it again, **Then** the attempt is refused and the first outcome stands.

---

### User Story 4 - Notice submitter contests a decision without an account (Priority: P2)

Someone who reported content through the notice form receives an outcome email with a case reference and a link. They open the case, enter the email address they reported with, receive a 6-digit code, and are in. They see the decision on their report, write an appeal with evidence, and follow replies. Their browser keeps access to that case for 30 days. They never see the affected member's submissions, and the affected member never learns who they are.

**Why this priority**: Reporters currently have no route to contest a "no action" outcome, which a regulator has already asked a design partner about. It depends on the case loop in Story 1.

**Independent Test**: Submit a notice without an account, close it with No action, open the case from the outcome email with an email code, file an appeal, overturn it as a reviewer and confirm the content is back in the review queue with the appeal attached.

**Acceptance Scenarios**:

1. **Given** a notice-handling team member viewing a notice, **When** they choose **No action**, **Then** a decision of type "no action" is recorded with its own case reference, and the reporter's outcome email contains that reference, the appeal deadline and a link to the case.
2. **Given** the case link, **When** the reporter enters the email address used on the notice and the code sent to it, **Then** they join the case as notice submitter and see the Decision panel and their side of the conversation.
3. **Given** the case link, **When** someone enters an email address that is not on a notice for that case and has no representative code, **Then** no code is sent, and the page shows the same neutral message it shows for a matching address, so nobody can learn who reported the content.
4. **Given** a verified reporter, **When** 30 days pass, or they choose to end access on that browser, **Then** the case asks for email verification again.
5. **Given** a reporter whose notice pointed at content they were never able to view (for example a link into a restricted category), **When** they open the Decision panel, **Then** they see the decision and the link they reported, but not the content or its author.
6. **Given** a case with both an affected member and a notice submitter, **When** each views the case, **Then** each sees their own submissions, replies the team addressed to them and the outcome, and sees nothing that identifies or quotes the other.
7. **Given** a "no action" case, **When** a reviewer overturns it, **Then** the reported content is back in the review queue with the appeal attached and the reporter is told by email.
8. **Given** five wrong codes for one verification, **When** a sixth is tried, **Then** the verification is refused and a new code must be requested.

---

### User Story 5 - Evidence the reviewer can rely on (Priority: P2)

A party adds up to 10 evidence items to an appeal or reply: uploaded files, links to other websites and links to posts or topics on the forum. A forum link becomes an **evidence card** showing the post's author, date, category and text, captured at the moment of filing so the reviewer still sees it if the post is later edited, hidden or deleted. The party can check their cards before the reviewer picks up the case. A card never shows anyone content they are not allowed to see.

**Why this priority**: Evidence is what removes the ~6 minutes of case reconstruction per appeal, but appeals are still valid without it.

**Independent Test**: File an appeal with a link to a visible post, a link to a post in a category the appellant cannot see, an upload and an external link; confirm what the appellant and the reviewer each see, then edit and delete the first post and confirm the reviewer's card is unchanged.

**Acceptance Scenarios**:

1. **Given** a party adding a link to a forum post they are allowed to view, **When** the appeal is posted, **Then** an evidence card with author, date, category and full text appears in the conversation for that party and for the reviewer.
2. **Given** a party adding a link to a post they are not allowed to view (a personal message they are not in, a restricted category, a staff-only post, a deleted or hidden post by someone else), **When** the appeal is posted, **Then** the party sees only that a forum link was attached, with no author, category, title or text; the reviewer sees the link and can open the post only if their own permissions allow it.
3. **Given** a card captured from a post that is later edited or deleted, **When** the reviewer opens the case, **Then** the card shows the post as it was at filing time.
4. **Given** a card whose post has since been removed or restricted, **When** a party who may no longer view that post opens the case or downloads the case file, **Then** the card's content is withheld from them.
5. **Given** a submission with 11 evidence items, **When** it is posted, **Then** it is refused with a message stating the limit of 10.
6. **Given** an uploaded evidence file, **When** someone who cannot see the case requests the file by its address, **Then** they do not receive it.
7. **Given** an external link, **When** the appeal is posted, **Then** it appears as a normal link with the site's standard link preview.

---

### User Story 6 - Representative acts for a party (Priority: P2)

A lawyer, union rep, parent or colleague is asked by a party to act for them. The party forwards their decision message. The representative opens **Appeals**, enters the case reference and the **representative code** from that message, verifies their own email address with a 6-digit code and joins the case on that party's side — no power of attorney, no paperwork. They post in the same conversation as the party they represent; the party sees who has joined and can remove them.

**Why this priority**: A stated need of two design partners, and required for members who cannot act for themselves; it depends on Stories 1 and 4.

**Independent Test**: Forward a decision email to a second mailbox, join with reference + representative code + email code, post in the case, confirm the party sees the post and the join notice, then remove the representative and confirm their access ends.

**Acceptance Scenarios**:

1. **Given** a valid case reference and that party's representative code, **When** a person verifies their own email address, **Then** they join as representative for that party, the party is notified, and the join appears in the case events.
2. **Given** a valid case reference but no or a wrong representative code, **When** a person verifies an email that is not on a notice for the case, **Then** they are not admitted and learn nothing about the case, including whether it exists.
3. **Given** a representative in a case, **When** they post, **Then** the party they represent and the reviewer see the post marked as from a representative, and parties on the other side do not see it.
4. **Given** a party viewing their case, **When** they remove a representative or reset the representative code, **Then** that representative's access ends at once (or, for a reset, the old code stops working) and the change is recorded in the case events.
5. **Given** a representative, **When** they view the case, **Then** they see what the party they represent sees and nothing more.

---

### User Story 7 - Outcomes apply themselves, safely (Priority: P2)

When a reviewer overturns or modifies a decision, the site applies it: a hidden post is shown, a removed post is recovered (or recovered and hidden), a silence or suspension ends or gets an earlier end date, and a "no action" report goes back to the review queue. The reviewer does not go and find the post or the user page. The outcome only ever undoes or lightens the decision under appeal — never something else that happens to affect the same post or account.

**Why this priority**: Self-applying outcomes are a headline goal; they are separated from Story 1 because the non-trivial cases (account measures, changed circumstances) can follow the first working loop.

**Independent Test**: For each decision type, file and overturn or modify an appeal and confirm the resulting state of the post or account; repeat with a second, later restriction in force and confirm it is left untouched.

**Acceptance Scenarios**:

1. **Given** each row below, **When** the reviewer confirms the outcome, **Then** the stated effect is in place and the case shows "Outcome applied":

   | Decision under appeal | Overturn | Modify |
   |---|---|---|
   | Post hidden | Post is visible again | Not offered |
   | Post removed | Post is recovered | Post is recovered and hidden |
   | Silenced | Silence ends | Silence ends on a new, earlier date |
   | Suspended | Suspension ends | Suspension ends on a new, earlier date |
   | Account deleted | Outcome recorded; person invited to register again; nothing restored | Not offered |
   | No action (notice) | Content returns to the review queue with the appeal attached | Not offered |

2. **Given** a Modify on a suspension or silence, **When** the reviewer enters an end date that is later than the current end date, **Then** the decision is refused; an appeal can never make a measure harsher.
3. **Given** a member silenced by decision A (now expired) and currently silenced by a later, separate decision B, **When** the appeal of A is overturned, **Then** A is recorded as overturned on the member's record and the silence from B remains in force.
4. **Given** a post removed by the decision under appeal and afterwards removed again for another reason, deleted by its author, or sitting in a deleted topic, **When** the appeal is overturned, **Then** the outcome is recorded, the later removal is not undone, and the reviewer is told that nothing was changed and why.
5. **Given** an expired restriction, **When** its appeal is overturned, **Then** the decision is marked as overturned on the member's record and no current state changes.
6. **Given** an outcome that cannot be applied at first, **When** it still cannot be applied 24 hours later, **Then** the case shows "Outcome not applied", the reviewers of the case and admins are alerted, and the parties are not told it was applied.
7. **Given** a category moderator who is not allowed to suspend or unsuspend members, **When** they attempt to decide a suspension appeal by any means, **Then** they are refused and no change is made.
8. **Given** an applied outcome, **When** staff look at the staff action log, **Then** they see who decided the appeal, the case, the outcome and what was changed.

---

### User Story 8 - Parties keep a record: the case file (Priority: P3)

Any party can download a **case file** for their case at any time: the decision and its reasons, the case events, their side of the conversation with evidence, and the outcome with its reason. It is a file their lawyer can store. It is produced for the person downloading it and contains only what that person is allowed to see on the case page.

**Why this priority**: Requested by partners' legal teams; the case page already gives the same information on screen.

**Independent Test**: Download the case file as the affected member, as the reporter and as a reviewer for the same case and compare each against the rules for what that role may see.

**Acceptance Scenarios**:

1. **Given** a party to a decided case, **When** they download the case file, **Then** it contains the decision type, community rule, facts, dates, case events (filed, joined, evidence added, decided, applied), their side's submissions and evidence, and the outcome with reason.
2. **Given** any party's case file, **When** it is inspected in full (visible text and underlying markup), **Then** it contains no name or identifier of the moderator who took the decision, of any reviewer, of anyone who flagged the content, no internal team notes and no assignment history.
3. **Given** the same case, **When** a reviewer downloads the file, **Then** theirs additionally contains the internal timeline they are allowed to see on the reviewer page.
4. **Given** someone who is not a party or reviewer of the case, **When** they request the case file address, **Then** they get the same "not found" result as for a case that does not exist.

---

### User Story 9 - Public register and transparency export (Priority: P3)

Anyone can open the **appeals register** and see that decisions are being appealed and reviewed: one row per case with reference, decision date, decision type, community rule, whether it was appealed, the outcome and days to decision, filterable by year and outcome. Admins can export the same data as CSV for the yearly transparency report and see a dashboard of appeals filed, share overturned and median days to decision by decision type.

**Why this priority**: Needed for transparency reporting and asked for by a regulator, but it reports on cases that the earlier stories create.

**Independent Test**: With a mix of appealed and unappealed decisions, open the register signed out, filter it, and compare it with the admin CSV export.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **When** a signed-out visitor opens it, **Then** they see the listed columns for every case and can filter by year and outcome.
2. **Given** any register row or the CSV, **When** it is inspected, **Then** it contains no username, email address, post text, link to the content, category name or reviewer identity.
3. **Given** a reference taken from the register, **When** a visitor uses it on the Appeals page with an email address of their own, **Then** they gain no access to the case and learn nothing beyond what the register already shows.
4. **Given** the register setting is turned off, **When** anyone opens the register address, **Then** it is not found; the admin export still works.
5. **Given** a non-admin, **When** they request the CSV export, **Then** they are refused.

---

### User Story 10 - Admin turns appeals on and configures them (Priority: P3)

An admin enables appeals (only possible when DSA reporting is on), chooses the appeals group, decides whether category teams hear content appeals, sets the appeal window (never below 180 days) and whether the public register is shown. Sites that still use the appeal email address see a notice suggesting they switch.

**Why this priority**: Configuration is small and mostly defaults; the feature works with defaults once enabled.

**Independent Test**: Toggle each setting and confirm its effect on messages, routing, the window and the register.

**Acceptance Scenarios**:

1. **Given** DSA reporting is off, **When** an admin tries to enable appeals, **Then** the change is refused with an explanation.
2. **Given** appeals are off, **When** a decision message is sent, **Then** it behaves exactly as today (appeal-email line if configured) and no appeal pages are reachable.
3. **Given** an admin sets the appeal window to 90 days, **Then** the change is refused; **given** they set it to 365, **Then** decisions recorded from then on are appealable for 365 days and deadlines already communicated are not shortened.
4. **Given** a site with an appeal email address configured and appeals off, **When** an admin opens the admin area, **Then** they see a notice suggesting they enable appeals.
5. **Given** appeals are enabled on a site with existing statements of reasons, **Then** every existing statement has a case reference, and those decided within the window are appealable.

---

### Edge Cases

- **Guessable references.** References are short, sequential and listed in the public register, so a reference alone must never open a case or reveal anything about it. Lookups for unknown, mistyped or inaccessible references all give the same neutral answer.
- **Verification abuse.** Repeated code requests for one address, one case or from one network location are rate limited; a code is only ever sent to an address that is entitled to join (a notice email on the case, or one presented with a valid representative code), so the form cannot be used to send mail to arbitrary addresses.
- **Deleted account.** The affected person has no account. They open the case with the reference from their deletion message and a verified email; they are recognised as the affected party only if that email matches the deleted account's address on record for the case. Overturn records the outcome and invites them to register again; no data is restored.
- **Both sides appeal.** A decision can have an affected member and one or more reporters. Whoever files first opens the case; the other side may add its own submission while the case is open. There is one case and one outcome, and each side's submissions stay confidential from the other.
- **Several notices, one decision.** Every reporter whose notice led to the decision can join as notice submitter; each sees only their own submissions.
- **Appellant is a moderator.** A moderator or category moderator whose own post was moderated appeals like any member and is excluded from reviewing that case.
- **Very small teams.** When a category team has fewer than three members eligible for the case, messages are signed with the site moderation team name instead of the category team name, so the signature does not point at one person.
- **Sole moderator site.** If nobody other than the decision-maker can review, the case waits for an admin; if the only admin is the decision-maker, the case stays open, admins are alerted that an independent reviewer is needed, and the case is never self-decided.
- **Team membership changes.** Eligibility to see, pick up and decide is evaluated when the action is attempted, not when the case was filed. If a category loses its moderation groups while a case is open, the case falls back to the appeals group.
- **Assigned reviewer becomes unavailable.** Admins and appeals group members can reassign; reassignment respects the same exclusions and is logged.
- **Content moved or topic changed.** If the post moved to another category after the decision, the case stays with the team for the category where the decision was taken.
- **Restriction changed outside the appeal.** If staff already lifted, shortened or extended the restriction, or the post was already restored, applying the outcome changes nothing further and the case records what was found.
- **Member signs out, or suspension ends, mid-case.** The case stays open; the member continues as an ordinary signed-in member. A permanently suspended member whose window has closed can no longer sign in; the outcome is also sent to them by email.
- **Notice URL does not resolve to a forum post.** The "no action" case shows the reported link as the content concerned and no snapshot.
- **Content too harmful to show again.** Where re-displaying the moderated content would be unlawful or harmful (for example another person's private data), staff can withhold it from the Decision panel and case file; the party sees a description in its place.
- **Chat decisions.** Decisions about chat messages are not appealable in the product in this release; their messages keep the appeal-email line when one is configured.
- **Appeals turned off with cases open.** No new appeals can be filed and no new decision messages offer one; cases already open stay reachable to their parties and reviewers until decided, and outcomes still apply.
- **Reference numbering.** Numbers restart at 000001 each calendar year, are never reused, and widen beyond six digits if a site exceeds 999,999 decisions in a year. Gaps are acceptable.
- **Abusive or excessive submissions.** Posting in a case and uploading are rate limited per party; reviewers can close a case by deciding it, after which parties can read but not post.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases, references and decision messages

- **FR-001**: The system MUST give every statement of reasons a unique case reference when it is recorded, in the form `DSA-<year>-<6-digit number>`, numbered in order within the calendar year.
- **FR-002**: The system MUST record, with each decision, the date until which it can be appealed: the decision date plus the configured appeal window (default 180 days, never less than 180). A recorded deadline MUST NOT be shortened afterwards.
- **FR-003**: The notice-handling team MUST be able to close a notice with **No action**; this MUST record a decision of type "no action" with its own case reference, with the reported content as the content concerned. "No action" records MUST NOT be treated as statements of reasons for any other purpose (for example classification or external reporting).
- **FR-004**: When appeals are enabled, every decision message the site already sends for a recorded decision — suspension, silence, post hidden, post removed, account deleted, and the notice outcome email — MUST include the case reference, the appeal deadline, an "Appeal this decision" link and that recipient's representative code, in place of the appeal-email line. When appeals are disabled, or the decision concerns a chat message, messages MUST behave as they do today.
- **FR-005**: A decision MUST be appealable throughout its window whether or not the restriction is still in force.
- **FR-006**: Each decision MUST be its own case, filed and decided separately. A decision MUST have at most one case and a case exactly one outcome; a decided case MUST NOT be reopened or decided again inside the product.
- **FR-007**: Existing statements of reasons MUST receive references and deadlines when the feature is deployed, so that decisions still inside the window are appealable from the first day.

#### Parties and access to a case

- **FR-008**: The parties to a case MUST be limited to: the affected member; each notice submitter whose notice led to the decision; and representatives admitted for one of those parties.
- **FR-009**: The affected member MUST reach their cases only while signed in as that member. The My appeals page MUST list only decisions about the signed-in member that are within their window or have a case.
- **FR-010**: A person without an account MUST prove control of an email address with a 6-digit code before joining a case, using the same verification the notice form uses: codes expire after 30 minutes and allow at most five attempts.
- **FR-011**: A verified person MUST be admitted as **notice submitter** only if the verified email matches a notice on that case; as **affected party** of an account-deletion case only if it matches the deleted account's address held for that case; and as **representative** only if they also present the current representative code of a party to that case. A case reference together with a verified email address that meets none of these MUST NOT grant any access.
- **FR-012**: Each party's representative code MUST be unguessable, specific to that party and case, usable only while the case can be appealed or is open, and resettable by that party. A representative MUST be attached to the party whose code they used.
- **FR-013**: A party MUST be notified when a representative joins on their behalf, MUST be able to see their current representatives, and MUST be able to remove any of them; reviewers MUST also be able to remove a representative. Removal MUST end that person's access immediately.
- **FR-014**: After verification, access from that browser MUST be limited to that one case and that one party role, last at most 30 days, and be endable by the person at any time. It MUST be protected against forgery and misuse to the same standard as a signed-in session.
- **FR-015**: The system MUST NOT reveal — through the case page, the Appeals lookup, verification, error messages, response timing a person could reasonably observe, or any message sent — whether a reference exists, whether an email address is associated with a case, or who reported content, to anyone not already admitted to that case.
- **FR-016**: Requests for verification codes, join attempts and reference lookups MUST be rate limited per email address, per case and per network origin, and a code MUST only be sent to an address entitled to join under FR-011.
- **FR-017**: Every way of reaching case information — pages, the data behind them, downloads, uploaded files, notifications, emails and live updates — MUST apply the same access decision: the person is a current party to that case or a current eligible reviewer of it (or an admin). Anyone else MUST receive the same result as for a case that does not exist.

#### Confidentiality between sides and what each party sees

- **FR-018**: A case MUST have one case record and one reviewer view containing every submission. Parties on the same side (a party and their representatives) MUST share one conversation. Parties on different sides (the affected member's side and each notice submitter's side) MUST NOT see each other's submissions, evidence, names, email addresses, usernames or the fact of each other's participation beyond the decision itself.
- **FR-019**: A reviewer MUST be able to address a reply to one side or to all sides, and MUST be shown clearly who will see it before sending. The outcome and its reason MUST go to all parties, and the reviewer MUST be warned of this when writing the reason.
- **FR-020**: The case page MUST show each party the Decision panel (decision type, community rule, facts, decision date, appeal deadline, the account concerned and the content concerned as it was when decided), their conversation, their evidence and the case status, subject to FR-021 to FR-023.
- **FR-021**: The content concerned and the account concerned MUST be shown in full to the affected member and their representatives. A notice submitter and their representatives MUST be shown the decision and the link they reported; they MUST be shown the content and its author only if that content was viewable by an anonymous visitor when the decision was taken, and MUST NOT be shown facts about the affected member's account beyond the decision type.
- **FR-022**: Staff MUST be able to withhold the content concerned from the Decision panel and case file when showing it again would be unlawful or harmful; the party then sees a description instead.
- **FR-023**: Email addresses of parties without an account MUST be visible only to admins and appeals group members; other reviewers and same-side parties see the role and the display name the person gave.

#### Protecting moderators and reporters

- **FR-024**: Nothing delivered to a party — the case page and the data behind it, live updates, notifications, emails, the case file, decision and outcome messages, and edit history — MUST contain the name, username, avatar, profile link, identifier or any other attribute of the moderator who took or classified the original decision, of any reviewer who replied to or decided the case, or of anyone it was assigned to. Hiding these in the display alone does not satisfy this requirement.
- **FR-025**: Reviewer replies and outcome messages MUST be shown to parties as from "The <site> moderation team", or "<Category> moderation team" when a category team handles the case and has at least three eligible members.
- **FR-026**: Nothing delivered to a party MUST identify who flagged the content, nor include internal team notes, flag scores, assignment history or the internal timeline.
- **FR-027**: Reviewers MUST see a case timeline combining the review history of the decision (flags, actions and their times, team notes), the statement of reasons and the case events. A reviewer MUST see in the timeline only information they are already permitted to see in the review queue.

#### Filing and evidence

- **FR-028**: An appeal MUST include a written explanation of 50 to 20,000 characters and MAY include up to 10 evidence items per submission: uploaded files, links to other websites, and links to posts or topics on the forum. Both limits MUST be enforced by the site, not only by the form.
- **FR-029**: Only a party to the case MAY file its appeal or post in its conversation, and only while the case can be appealed or is open. After a decision the conversation MUST be read-only for parties.
- **FR-030**: A forum link in a submission MUST become an evidence card capturing the post's author, date, category and text at the time of submission, and that capture MUST remain available to reviewers if the post is later edited, hidden or deleted.
- **FR-031**: An evidence card's content MUST be captured for and shown to the submitting party only if that party was permitted to view that post at the time of submission. For an accountless party this means the post was viewable by an anonymous visitor. Otherwise the party MUST see only that a forum link was attached, with nothing about the post, and MUST NOT be able to tell whether the post exists.
- **FR-032**: Every viewer of an evidence card — other same-side parties, representatives and reviewers — MUST see its content only if that viewer is themselves permitted to view the underlying post; a party who is no longer permitted to view a post (because it was since removed, hidden or restricted) MUST no longer be shown the captured content, on the case page or in the case file. Reviewers with permission keep the captured version.
- **FR-033**: Parties MUST see their evidence cards in the conversation as soon as they are captured, in the same form the reviewer sees them (subject to FR-031 and FR-032).
- **FR-034**: Uploaded evidence MUST be retrievable only by people who can see that side of the case, and MUST be subject to the site's existing file type and size limits. Uploads by accountless parties MUST additionally be rate limited.
- **FR-035**: External links MUST appear as normal links with the site's standard link preview and its existing safeguards.
- **FR-036**: The case conversation and everything in it MUST be reachable only through the case page. It MUST NOT appear in, or be retrievable through, search, topic lists, activity streams, profiles, feeds, direct post or topic addresses, link previews, quotes, backlinks, exports available to non-admins, or outgoing integrations.
- **FR-037**: Posts in a case MUST NOT notify, mention, message or otherwise reach anyone outside the case, and MUST NOT count toward a member's public activity, statistics, trust level or badges.

#### Suspended members and appeal mode

- **FR-038**: A suspended member MUST have appeal access when, and only when, they have a decision about them still inside its window or a case that is not yet decided. Appeal access MUST be evaluated on every request from the member's current state, not fixed at sign-in.
- **FR-039**: A suspended member with appeal access MUST be able to sign in with any sign-in method available to them. Only the suspension check is relaxed: every other sign-in condition (credentials, second factor, account activation and approval, blocked addresses, rate limits) MUST still apply.
- **FR-040**: While a member is suspended and signed in, the site itself MUST refuse every request except those needed for: My appeals; the member's own case pages; filing, replying, uploading evidence and drafting within those cases; notifications about those cases; downloading their case files; and signing out. This MUST hold for every kind of client and credential, and MUST NOT depend on the interface hiding anything.
- **FR-041**: In appeal mode the member MUST NOT be able to read any other site content, see other members, send messages, change their profile, email, credentials or preferences, create access keys or tokens, or use any credential created before the suspension to do so.
- **FR-042**: In appeal mode the interface MUST replace the site header, sidebar and navigation with the appeals layout, and any other page MUST redirect to My appeals.
- **FR-043**: In appeal mode the member MUST see only notifications and drafts that belong to their own cases.
- **FR-044**: Appeal mode MUST end when the suspension ends (the member becomes an ordinary member without signing in again), when appeal access ends under FR-038 (the member is signed out), or when the member signs out.
- **FR-045**: The appeal-mode session MUST follow the site's normal session lifetime.

#### Routing and independent review

- **FR-046**: When a case is filed it MUST be routed as follows: for decisions about content (post hidden, post removed, no action) taken in a category that has category moderation groups, and when category routing is enabled, to those groups; in every other situation — including all decisions about an account (silence, suspension, account deletion), wherever the flagged post was — to the appeals group.
- **FR-047**: A person MAY see, pick up, reply to or decide a case only if, at the time of the action, they are a member of the team the case is routed to (or an admin) AND they are themselves permitted to take and to reverse that kind of decision on that content or account directly. The automatic application of an outcome MUST NOT enable anyone to bring about a change they could not make themselves.
- **FR-048**: The following people MUST NOT be able to pick up, be assigned, reply to or decide a case, and it MUST NOT be offered to them, whatever their role (including admin): whoever took the decision under appeal; whoever classified its statement of reasons; whoever flagged or reported the content; and any party to the case.
- **FR-049**: If every member of the routed team is excluded, the case MUST go to the appeals group; if nobody eligible is there, to admins; if nobody eligible exists at all, the case MUST remain undecided and admins MUST be alerted.
- **FR-050**: Reviewers MUST find cases under an **Appeals** tab in the review queue, showing only cases they are eligible for, with filters for status, decision type and age.
- **FR-051**: Admins and appeals group members MUST be able to reassign a case to another eligible reviewer; every reassignment MUST be logged.
- **FR-052**: A reviewer MUST be able to reach a member's other cases from the case only where the reviewer is independently permitted to see those cases and the member's admin page.

#### Outcomes

- **FR-053**: An eligible reviewer MUST be able to decide a case as **Uphold**, **Overturn** or **Modify**, with a mandatory written reason. Modify MUST be offered only for removed posts (recover and hide) and for silences and suspensions (a new end date).
- **FR-054**: A Modify end date MUST be earlier than the end date currently in force for that restriction. No outcome MAY make a measure longer, broader or more severe.
- **FR-055**: Outcomes MUST be applied automatically as set out in the table in User Story 7, using the same behaviour staff get when they perform the action by hand (including the usual notices and logs).
- **FR-056**: An outcome MUST change the current state of a post or account only if that state is still the result of the decision under appeal. If the post or account is now subject to a different or later measure, or the state was already changed by other means, the outcome MUST be recorded against the decision without touching that state, and the case MUST show what was and was not changed.
- **FR-057**: Eligibility and the validity of the outcome MUST be checked when the reviewer decides and the state checked again when the outcome is applied. Applying MUST be safe to repeat.
- **FR-058**: If an outcome cannot be applied, the system MUST keep trying for 24 hours; the case MUST show "Outcome applied" only after success, and after 24 hours of failure MUST show "Outcome not applied" and alert the case's reviewers and admins.
- **FR-059**: All parties MUST be told the outcome and reason: members by notification (and by email when they cannot sign in), everyone else by email, signed as in FR-025.
- **FR-060**: When a "no action" decision is overturned, the returned review item MUST NOT be handled by the person who took the "no action" decision.

#### Notifications and email

- **FR-061**: Members MUST be notified of new replies addressed to their side through normal notifications. Accountless parties MUST receive an email saying there is a new reply, at most once an hour per case, containing a link back to the case and none of the conversation content.
- **FR-062**: Emails to accountless parties MUST only go to verified addresses and MUST let the recipient stop further emails for that case.

#### Case file

- **FR-063**: Any party and any eligible reviewer MUST be able to download a case file at any time while they have access to the case.
- **FR-064**: The case file MUST be produced for the person requesting it and contain exactly what that person may see on their case page: for a party, the decision and reasons, the party-visible case events, their side's conversation and evidence, and the outcome — subject to FR-018 to FR-026 and FR-031 to FR-032. Only reviewers' case files MAY include the internal timeline.

#### Transparency

- **FR-065**: When the register is enabled, a public appeals register MUST list every case with: reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision; filterable by year and outcome and covering all years.
- **FR-066**: The register and the export MUST NOT contain usernames, email addresses, content, links to content, category names, or staff identities.
- **FR-067**: Admins, and only admins, MUST be able to export the register data as CSV.
- **FR-068**: Admins MUST have a dashboard showing appeals filed, percentage overturned and median days to decision, by decision type.
- **FR-069**: The case page MUST show the out-of-court dispute settlement information the admin has configured, when any is configured.

#### Logging

- **FR-070**: The staff action log MUST record: appeal decided (the deciding reviewer, case, outcome), appeal outcome applied (case, what was changed or why nothing was changed, and the deciding reviewer on whose authority it was applied) and appeal reassigned.
- **FR-071**: Each case MUST keep its events — filed, party joined, representative removed, evidence added, assigned, decided, applied or not applied — with times.

#### Configuration and rollout

- **FR-072**: Admins, and only admins, MUST be able to configure: appeals on/off (default off; cannot be on unless DSA reporting is on); the appeals group (default moderators); category routing (default on); appeal window in days (default 180, minimum 180); and public register on/off (default on).
- **FR-073**: When appeals are off, no appeal page, lookup, register or suspended-member sign-in MUST be available, except as needed to finish cases already open.
- **FR-074**: Sites with an appeal email address configured and appeals off MUST show admins a notice suggesting they enable appeals.
- **FR-075**: The case page for accountless parties MUST be shown in the language their browser requests when the site has it, otherwise in the site's default language.

### Key Entities *(include if feature involves data)*

- **Decision (statement of reasons)**: An existing record of one moderation action taken from the review queue, or a "no action" closure of a notice. Gains a case reference and an appeal deadline. Has a decision type, community rule, facts, date, the account concerned, the content concerned as it was when decided, and who took and classified it (internal only).
- **Appeal case**: The appeal of one decision; at most one per decision. Has a status (open, under review, decided), the team it is routed to, the assigned reviewer, the outcome (upheld, overturned, modified), the reason, any modified end date, whether and when the outcome was applied, and who decided it (internal only).
- **Party**: A participant in a case with a role — affected member, notice submitter or representative — a side, and either a member account or a verified email address plus a display name. A representative is linked to the party they act for.
- **Representative code**: An unguessable, resettable secret per party per case that lets that party authorise representatives by forwarding their decision message.
- **Case access**: A time-limited (30 days), revocable grant tying one browser to one party in one case.
- **Case conversation**: The submissions and replies in a case, separated by side for parties and combined for reviewers; not part of the forum's ordinary topics.
- **Evidence item**: An upload, an external link or a forum link attached to a submission. A forum link has an evidence card: a capture of the post at submission time, with the record of whether the submitter was permitted to view it.
- **Case event**: A timestamped entry in a case's history (filed, joined, evidence added, assigned, decided, applied). Some events are internal only.
- **Case timeline**: The reviewer-only combined history of the decision and the case.
- **Register entry**: The public, non-identifying summary of a case.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of decisions recorded while appeals are enabled carry a case reference and can be appealed by the affected person for at least 180 days.
- **SC-002**: On design-partner sites, the median time from filing to decision is under 5 days, and at least 90% of appeals are decided within 14 days.
- **SC-003**: Appeal emails arriving at sites' appeal email addresses fall by 80% within three months of the site enabling appeals.
- **SC-004**: A reviewer can open a case and see the decision, the content and the history without leaving the case page; time spent reconstructing a case falls from about 6 minutes to under 1 minute.
- **SC-005**: 100% of overturned and modified outcomes are applied without a reviewer acting on the post or account by hand, or are flagged as not applied within 24 hours.
- **SC-006**: In testing of every party-facing surface (pages and the data behind them, notifications, emails, case files), zero items reveal the identity of a moderator, reviewer or flagger, and zero items reveal one side's identity or submissions to the other side.
- **SC-007**: Zero appeals are decided by the person who took the decision, by a party to the case, or by someone not permitted to take that kind of decision directly.
- **SC-008**: In testing, a suspended member in appeal mode can complete an appeal end to end, and 100% of attempts to read or change anything outside their own appeals are refused.
- **SC-009**: In testing, nobody who holds only a case reference (for example from the public register) can open a case, join it or learn anything about it beyond the register.
- **SC-010**: In testing, no evidence card, Decision panel or case file shows any person content they are not permitted to view on the forum itself.
- **SC-011**: A suspended member can go from the decision message to a filed appeal in under 5 minutes; an accountless reporter can go from the outcome email to a filed appeal in under 5 minutes including email verification.
- **SC-012**: Admins can produce the yearly appeal figures (decisions, appeals, outcomes, median days to decision) in under 2 minutes, and the public register matches the export exactly.
- **SC-013**: Support tickets about "suspended user can't appeal", "where do appeals go", "appeal stats" and "let reporters contest decisions" fall by at least 75% in the two quarters after general availability.

## Assumptions

### Decisions where this specification departs from, or tightens, the PRD

These were decided without a stakeholder available. Each keeps the PRD's goal and changes the mechanism where the PRD's wording would have conflicted with its own goals (G4, G5), with the site's existing permission model, or with the confidentiality of members and reporters. They should be confirmed with the PM, eng lead and Trust & Safety advisor before planning.

- **A reference plus any verified email does not admit a representative (PRD FR-8, Flow C).** References are sequential and published in the register, so the PRD's rule would let anyone join any case and read the account, the moderated content and the conversation. Representatives instead need the party's representative code, which is in the decision message the party forwards. There is still no power of attorney or paperwork. The party can see, remove and re-key representatives.
- **Sides do not share one conversation (PRD FR-9).** A single thread for the affected member and the reporter would disclose reporters to the people they reported and the member's defence and evidence to the reporter. The reviewer still has one case and one view; parties see their own side. "The reviewer answers once" is kept by letting a reply be addressed to all sides.
- **Evidence cards respect what the submitter may view (PRD §7.5).** Capturing any linked post regardless of permission would let a party read any post on the site — personal messages, restricted categories, deleted content — by linking to it. Posts the submitter cannot view are still passed to the reviewer as a link, which covers "look at the post I was replying to" when that post was moderated. Captured content is also withheld from party views once the party may no longer view the post.
- **The party case file is not the reviewer timeline (PRD §9).** The reviewer timeline names the flagger, the acting moderator and internal notes, which contradicts G4. Each person's file contains what that person may see; parties get the reasons, events, their conversation and the outcome.
- **Appeal mode is enforced by the site, not only by the interface (PRD §7.2).** The PRD describes the suspended member as an ordinary signed-in user with a layout and route guard in the interface. On its own that would leave the whole site usable by a suspended account through direct requests. This spec requires the restriction on every request, scopes notifications and drafts to the member's cases, and derives appeal mode from current state rather than a flag set at sign-in.
- **Account decisions are never routed to category teams (PRD §7.3).** Category moderators cannot suspend, unsuspend, silence or delete members today. Routing suspension appeals to them by the flagged post's category, with outcomes applied by the system, would let them reverse site-wide account measures and view account-level history. Category teams hear appeals of content decisions in their category; account decisions go to the appeals group. More generally a reviewer must be permitted to take and reverse the decision themselves (FR-047).
- **Outcomes only undo the decision under appeal (PRD §7.6, FR-20).** Members have one current suspension and silence state but may have several decisions. "Unsuspend" or "unsilence" on overturn would also lift a later, unrelated measure — notably when an expired decision is appealed (PRD FR-4). The outcome changes current state only when it still stems from the decision under appeal; otherwise it is recorded on the member's record.
- **Outcome application is attributed.** The change is applied automatically, but the log names the reviewer on whose authority it was applied, and the reviewer's permission is checked at decision time.
- **Independence exclusions are wider than the decision-maker (PRD FR-18).** Parties to the case, the flagger/reporter and the person who classified the statement are also excluded, and the exclusion applies to admins.
- **Small-team signature.** Category team names are used only when the team has at least three eligible members; otherwise the site team name is used, so the signature does not identify an individual.
- **Staff can withhold moderated content from the Decision panel** where re-displaying it would be unlawful or harmful.
- **Emails of accountless parties are visible to admins and appeals group members only**; representatives and accountless reporters give a display name when joining.

### Resolved open questions from the PRD

- The register shows cases from all years, filterable by year (PRD leaning).
- The case page for accountless parties follows the browser's language, falling back to the site default (PRD leaning).
- Reviewers cannot formally extend the 14-day target in v1; 14 days is a measured target, not an enforced deadline, and reviewers can tell parties about delays in the conversation.
- Out-of-court dispute settlement information is admin-configured text and links shown on the case page; nothing is shown when it is empty. No fixed list ships in v1.

### Other assumptions

- Decisions that have a statement of reasons and are inside the window are appealable even if they were taken before appeals were enabled; decisions with no statement of reasons are not appealable in the product.
- A decided case is final inside the product; there is no second appeal. Parties are pointed to the configured dispute-settlement information.
- The year in a reference is the calendar year of the decision in UTC.
- Case references are distinct from the existing notice references (which also start with "DSA-"); messages that contain both label them clearly.
- The affected person in an account-deletion case is recognised by the deleted account's email address. Only as much as is needed to recognise that address is kept, and only until the appeal window and any open case end.
- A deletion message is sent to the person when an account is deleted from the review queue; if none is sent today, one is added carrying the reference, link and representative code.
- Members with an account who are notice submitters may join their case either through email verification or, when signed in with the same verified address, directly.
- The original decision-maker does not see the case in their Appeals tab and cannot post in it; a reviewer who needs their input asks them outside the case.
- The appeals group is whatever group the admin selects; selecting it grants its members the power to decide appeals routed to it, and the setting description says so. FR-047 still applies to each member.
- Posting limits for case conversations follow the site's existing rate limits for new posts and uploads unless planning finds they need to be stricter for accountless parties.
- Case conversations, evidence and case files are kept as long as the decision record they belong to.
- Beta and GA dates, partner calls and hosted rollout sequencing in the PRD are delivery planning and are not requirements of this specification.
- Out of scope for v1, as in the PRD: out-of-court dispute settlement beyond showing configured information; appeals of chat-message decisions; restoring deleted accounts; AI-assisted triage.
- Depends on the existing DSA reporting features: statements of reasons recorded from the review queue, community rules, the notice form and its email verification, the notice-handling group, and the existing decision messages.
