# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Moderation Appeals: built-in appeals for moderation decisions (v1.3, approved for build). Give every member affected by a moderation decision, and every person who reported content through the notice form, a way to appeal the decision inside Discourse: a case reference per decision, a case page with the decision and a conversation with the reviewing team, evidence, one-click Uphold / Overturn / Modify outcomes that apply themselves, appeal access for suspended members, access by email code for people without an account and for representatives, routing to category teams, a public appeals register and a transparency export. Ships in core behind `dsa_appeals_enabled` (off by default; requires `dsa_reporting_enabled`)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Affected member appeals a decision about them (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced or suspended, receives the usual decision message. It now carries a short case reference, the date until which the decision can be appealed and an **Appeal this decision** link. Signed in, the member opens **My appeals**, sees every decision about them from the appeal window, opens the case, reads what was decided and why (the decision type, the community rule, the facts, the date and the content concerned as it was when the decision was taken), writes an explanation of why the decision was wrong, and follows the conversation with the moderation team until the case is decided.

**Why this priority**: This is the core complaint-handling flow the DSA requires and the replacement for "email this address to appeal". Without it nothing else has value.

**Independent Test**: Take a moderation decision against a test member from the review queue, confirm the decision message carries a reference and link, sign in as that member, file an appeal from My appeals and confirm the case appears for the reviewing team with the decision attached.

**Acceptance Scenarios**:

1. **Given** appeals are enabled and a moderator hides a member's post from the review queue, **When** the decision is recorded, **Then** it receives a unique case reference in the form `DSA-<year>-<6-digit number>` and the member's decision message shows the reference, the last day to appeal and an appeal link instead of the appeal email address line.
2. **Given** a signed-in member with three recorded decisions in the appeal window, **When** they open My appeals, **Then** they see exactly those three decisions, each with its reference, status and a way to appeal or open the case, and no decisions about anyone else.
3. **Given** a member on their case page, **When** they submit an explanation shorter than 50 characters or longer than 20,000 characters, **Then** the appeal is not filed and they are told the allowed length.
4. **Given** a member who files a valid appeal, **When** the appeal is filed, **Then** the case becomes open, is routed to a reviewing team, and the member can keep posting in the case conversation until the case is decided.
5. **Given** a decision whose appeal window has passed, **When** the member opens it, **Then** they can read the decision but cannot file an appeal.
6. **Given** a decision whose restriction has already ended (for example an expired silence) but which is still inside the appeal window, **When** the member files an appeal, **Then** it is accepted.
7. **Given** a signed-in member, **When** they try to open a case about another member that they are not a party to, **Then** they are refused and learn nothing about the case.

---

### User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

A reviewer finds filed appeals in the review queue under an **Appeals** tab. The reviewer case page shows the decision, the conversation, the evidence and a timeline of the whole history of the decision. The reviewer can reply to the parties (shown to them under the team's name), then choose **Uphold**, **Overturn** or **Modify**, give a reason, and confirm. The platform applies the outcome and tells every party.

**Why this priority**: An appeal that cannot be decided, or whose outcome a reviewer has to apply by hand, does not solve the problem. Together with Story 1 this is the minimum viable feature.

**Independent Test**: With a filed appeal against a suspension, sign in as an eligible reviewer who did not take the decision, overturn it with a reason, and confirm the suspension ends, the case shows the outcome as applied, the member is notified, and the staff action log records the decision.

**Acceptance Scenarios**:

1. **Given** a filed appeal, **When** an eligible reviewer opens the Appeals tab, **Then** the case is listed and can be filtered by status, decision type and age.
2. **Given** a reviewer on a case page, **When** they choose an outcome without a reason, **Then** the decision is not recorded.
3. **Given** an appeal against a hidden post, **When** the reviewer overturns it, **Then** the post is visible again, the case shows "Outcome applied", and all parties are notified with the reason, signed by the moderation team.
4. **Given** an appeal against a suspension, **When** the reviewer modifies it with a new end date, **Then** the new date must be earlier than the end date under appeal, and the suspension then ends on the new date.
5. **Given** the reviewer who took the decision under appeal, **When** they try to pick up or decide that case by any means, **Then** they are refused, whatever their role.
6. **Given** a case that has already been decided, **When** a second reviewer tries to decide it, **Then** the first decision stands and nothing is applied twice.
7. **Given** a reviewer reply in the case conversation, **When** a party reads it on the page, in a notification, in an email or in the case file, **Then** it is attributed to the moderation team and nothing identifies the reviewer.
8. **Given** an upheld decision, **When** the case closes, **Then** nothing about the member's restriction or the content changes and all parties receive the reason.

---

### User Story 3 - Suspended member appeals their suspension (Priority: P2)

A suspended member follows the appeal link in their suspension message and signs in with their usual sign-in method. Instead of the "your account is suspended" error they land on My appeals in **appeal mode**: a stripped-down layout where they can see their decisions and case pages, write in the case conversation with the normal composer, upload evidence, and receive notifications about their cases. Everything else on the site remains unavailable to them, exactly as it is for a suspended member today.

**Why this priority**: Suspension is the decision members most want to appeal and the one they cannot appeal in-product today. It builds on Stories 1 and 2 and carries the highest risk, because it changes who is allowed to sign in.

**Independent Test**: Suspend a test member from the review queue, sign in as them, confirm they land on My appeals and can file an appeal, then confirm that every other part of the site — including direct requests that bypass the appeals layout — still treats them as suspended.

**Acceptance Scenarios**:

1. **Given** a suspended member with a decision inside its appeal window, **When** they sign in with any sign-in method available to their account (including any second factor they have set up), **Then** they are signed in and land on My appeals.
2. **Given** a suspended member with no open case and no decision inside its appeal window, **When** they try to sign in, **Then** they are refused with today's suspension message.
3. **Given** a member in appeal mode, **When** they navigate to any other page, **Then** they are sent back to My appeals.
4. **Given** a member in appeal mode, **When** they attempt anything other than using their own cases — reading restricted content, posting or replying anywhere outside their own case conversations, messaging, chatting, reacting, flagging, editing their profile, using an API credential, or using staff functions if their account has a staff role — by any route including direct requests, **Then** the platform itself refuses, independently of what the appeals layout shows.
5. **Given** a member in appeal mode, **When** their suspension ends or is overturned, **Then** their next page view is a normal signed-in session with the regular site.
6. **Given** a member in appeal mode, **When** their last appealable decision passes its window and no case of theirs is open, **Then** their access ends at their next request and they are treated as any suspended member.
7. **Given** a member in appeal mode whose appeal was upheld, **When** they return, **Then** they can still read their cases and appeal other decisions still inside the window, but cannot post in the decided case.

---

### User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

Someone reported a post through the notice form, with or without an account. The team reviews the notice and closes it with **No action**. The submitter's outcome email carries a case reference and a link. They open the case, prove they control the email address the notice was sent from with a 6-digit code, read the decision, and file an appeal. Their browser keeps access to that case for 30 days. If the appeal is overturned, the content goes back to the review queue with the appeal attached.

**Why this priority**: Reporters currently have no way to contest a decision, which design partners' regulators have asked about. It needs the accountless access path, which Story 5 depends on.

**Independent Test**: Submit a notice from an address with no account, close it with No action, open the case link from the outcome email in a fresh browser, verify the address with the emailed code, file an appeal and confirm it reaches the Appeals tab.

**Acceptance Scenarios**:

1. **Given** a notice in the team's inbox, **When** a team member closes it with No action, **Then** a decision of type "no action" is recorded with its own case reference and the notice's content as the content concerned, and the submitter is emailed the outcome with the reference and a case link.
2. **Given** a person on the case access page, **When** they enter the address the notice was submitted from and the correct emailed code, **Then** they are admitted as notice submitter and their browser keeps access to this one case for 30 days.
3. **Given** a person who enters a wrong code repeatedly, **When** the attempt limit is reached, **Then** the code stops working and a new one must be requested, subject to limits on how often codes are sent.
4. **Given** a person who enters an email address that has no standing on the case, or a reference that does not exist, **When** they request access, **Then** they see the same response as anyone else and gain no access and no confirmation that the case or the address exists.
5. **Given** a browser with access to one case, **When** it requests a different case, **Then** it is treated as having no access.
6. **Given** an overturned "no action" decision, **When** the outcome is applied, **Then** the reported content is back in the review queue with the appeal attached, and the submitter is told by email.

---

### User Story 5 - Representative acts for a party (Priority: P3)

A party asks someone else — a union rep, lawyer, parent or colleague — to handle their appeal. The party passes on the invitation they received with the decision (or creates one from their case page). The representative opens **Appeals**, enters the case reference and the invitation code, verifies their own email address with a code, and joins the case as that party's representative. No power of attorney or other paperwork is asked for. The party is told that a representative has joined, sees the representative's posts in the same conversation, and can remove the representative.

**Why this priority**: Important for two design partners, but the feature is useful without it and it depends on Story 4's access path.

**Independent Test**: As a party, forward the invitation to a second person; as that person, join with reference, invitation and own verified email; confirm they can post in the party's conversation, that the party is notified, and that someone with only the reference cannot join.

**Acceptance Scenarios**:

1. **Given** a person holding a valid case reference and a valid invitation from a party, **When** they verify their own email address, **Then** they join as that party's representative and can read and post in that party's conversation, add evidence and download the case file.
2. **Given** a person who knows a case reference only (for example from the public register, or by guessing the next number), **When** they verify an email address that has no standing on the case, **Then** they do not join and see nothing about the case.
3. **Given** a representative has joined, **When** the party next opens the case, **Then** they see who is representing them and can remove that representative, after which the representative's access stops immediately.
4. **Given** a representative posts an appeal, **When** the reviewer reads the case, **Then** the submission is clearly marked as coming from a representative of the named party.

---

### User Story 6 - Evidence in an appeal (Priority: P3)

A party supports their appeal with up to 10 evidence items: uploaded files, links to other websites, and links to posts or topics on this forum. Links to this forum become **evidence cards** that show the post as it was when the evidence was submitted, so the reviewer sees what the party pointed at even if the post changes later. The party sees the cards as the reviewer will, so they can check they attached the right post.

**Why this priority**: Evidence makes appeals faster to decide, but a written appeal is already decidable without it.

**Independent Test**: File an appeal with one upload, one external link and one link to a forum post the appellant can see; edit the forum post afterwards; confirm the card still shows the original text to both the party and the reviewer. Repeat with a link to a post the appellant cannot see and confirm no content from it is shown to any party.

**Acceptance Scenarios**:

1. **Given** an appeal with a link to a forum post the submitting party is allowed to see, **When** the evidence is captured, **Then** a card shows the post's author, date, category and full text as they were at capture time, and it still does after the post is later edited, hidden or deleted.
2. **Given** a link to a post the submitting party is not allowed to see (for example a personal message between other people, a post in a category they have no access to, a staff-only post, or a post deleted before they submitted the link), **When** the evidence is captured, **Then** no party is shown any content, author or other detail of that post — only that a link to unavailable content was submitted.
3. **Given** the same link, **When** a reviewer opens the case, **Then** the reviewer sees the post's content only if their own permissions on the forum allow them to see that post.
4. **Given** a link to another website, **When** it is submitted, **Then** it appears as an ordinary link with its usual preview.
5. **Given** a party who already has 10 evidence items on the case, **When** they try to add another, **Then** it is refused with an explanation.
6. **Given** a file uploaded as evidence, **When** someone who cannot see the case requests it, **Then** they cannot retrieve it.

---

### User Story 7 - Transparency: public register and admin export (Priority: P3)

Anyone can open the **appeals register** and see, for each recorded decision, its reference, decision date, decision type, community rule, whether it was appealed, the outcome and the days to decision, filtered by year and outcome. It contains no usernames, no email addresses and no content. Admins can export the same data as CSV for the yearly transparency report and see headline numbers on a dashboard.

**Why this priority**: Required by partners' regulators and for the transparency report, but it only reports on what the other stories produce.

**Independent Test**: With a mix of appealed and unappealed decisions, open the register signed out, check each row against the cases, filter by year and outcome, and download the CSV as an admin.

**Acceptance Scenarios**:

1. **Given** the register is enabled on a public site, **When** a signed-out visitor opens it, **Then** they see one row per recorded decision with the listed fields and nothing that names or quotes any person or content.
2. **Given** a visitor filters by year and outcome, **When** the filter is applied, **Then** only matching rows are listed.
3. **Given** the register is disabled by an admin, **When** anyone opens its address, **Then** it is not available.
4. **Given** an admin, **When** they export the transparency CSV, **Then** it contains the same fields and rows as the register; **Given** a non-admin, **Then** the export is refused.
5. **Given** a visitor who copies a reference from the register, **When** they use it on the case access page, **Then** the reference alone gives them no access to the case (see Story 5, scenario 2).

---

### Edge Cases

- **Two decisions, one restriction.** A member's 7-day silence (decision A) has expired and they are now silenced again under a later, separate decision B. Overturning A must not lift the silence imposed by B: the outcome of A is recorded and the member told, but the current restriction, which belongs to B, stays until B itself is overturned or ends. The same applies to suspensions and to a post that was hidden or removed again under a later decision.
- **The thing to restore has changed.** The post under appeal was since deleted by its author, its topic was removed, or the account was deleted. The outcome is recorded, parties are told what could and could not be restored, and the reviewer sees that nothing (or only part) was applied.
- **Modify with a date that has already passed.** The restriction ends at once. A new date that is not earlier than the end date under appeal is refused.
- **Outcome cannot be applied.** If applying keeps failing for 24 hours, the case shows that the outcome is not applied and admins are alerted; parties are not told that a restriction has been lifted until it has.
- **No independent reviewer.** If the routed team has no eligible member other than the decision-maker, the case goes to the appeals group; if nobody eligible exists there either, it waits unassigned and admins are alerted. It is never decided by the decision-maker.
- **Decision-maker unknown.** For a decision whose decision-maker cannot be established (for example some backfilled records), only admins and appeals group members may decide.
- **Automated decisions.** A decision taken without a human moderator is appealable like any other and is always reviewed by a person.
- **Reviewer is involved.** A reviewer who is a party to the case (the affected member, a notice submitter or a representative) can neither see the reviewer side of the case nor decide it.
- **Team changes.** A person who leaves the routed team or the appeals group loses reviewer access to its cases at once; if the category's moderation groups are removed, its undecided cases fall back to the appeals group.
- **Member and reporter on the same case.** A member is suspended after a notice. The member and the notice submitter are both parties, and neither learns the other's identity, contact details or submissions.
- **Several notice submitters.** Each is a separate party and none sees another's identity or submissions.
- **Deleted account.** The former account holder has no account to sign in to; they reach the case with the reference and a code sent to the address the account had when it was deleted.
- **Silenced member.** A silenced member can post in their own case conversations even though they cannot post elsewhere.
- **Replies and responders.** People who merely replied to a removed post and receive a courtesy message are not parties; their message carries no case reference or appeal link.
- **Chat decisions.** Decisions about chat messages are not appealable in-product in v1; their messages keep the appeal email line when one is configured.
- **Appeals switched off.** Turning `dsa_appeals_enabled` or `dsa_reporting_enabled` off stops new appeals, sign-in in appeal mode and the appeal links in new messages; existing cases remain readable by reviewers.
- **Second appeal.** A decided case cannot be reopened or appealed again in-product; the case page points to out-of-court dispute settlement where the site has configured it.
- **Abuse of the case conversation.** A party floods a case with posts or uploads, or uses it to abuse the team. Posting and upload limits apply, and reviewers can report the conduct to admins; a case conversation is never a way round a suspension.
- **Reference confusion.** Existing notice references also begin with `DSA-`; a notice reference typed into the case form must not open, or be mistaken for, a case.
- **Year boundary and simultaneous decisions.** Numbering restarts at 000001 each year, and two decisions recorded at the same moment never share a reference.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and references**

- **FR-001**: Every statement of reasons MUST receive a unique case reference when it is recorded, in the form `DSA-<year>-<6-digit number>`, numbered consecutively within the year of the decision.
- **FR-002**: The notice inbox MUST offer a **No action** way to close a notice, which records a decision of type "no action" with its own case reference and the notice's content as the content concerned.
- **FR-003**: When appeals are enabled, every decision message sent to the person the decision is about (suspension, silence, post hidden, post removed) and the notice outcome email MUST include the case reference, the last day to appeal and an **Appeal this decision** link, in place of the appeal email line. Messages to anyone who is not a party MUST NOT include them.
- **FR-004**: A decision MUST be appealable for `dsa_appeal_window_days` after it was taken (default 180, never less than 180), including when its restriction has already ended. The last day to appeal is fixed when the decision is recorded and is not shortened by later setting changes.
- **FR-005**: Each decision MUST be its own case, appealed and decided separately. At most one case exists per decision, and a decided case MUST NOT be appealed or decided again.
- **FR-006**: Existing statements of reasons MUST receive references and appeal deadlines when the feature is installed, so that decisions still inside the window are appealable on day one. Decisions with no statement of reasons, and decisions about chat messages, are not appealable in-product.
- **FR-007**: The case reference MUST serve only to identify a case. Knowing a reference MUST never, alone or combined with control of an arbitrary email address, give access to any non-public information about the case.

**Parties and access**

- **FR-008**: The parties to a case are: the affected member; each notice submitter whose notice led to the decision; and representatives, each acting for one specific party.
- **FR-009**: The affected member MUST reach their cases while signed in, through the decision message link or My appeals, which lists only decisions about them that are inside the appeal window or have a case.
- **FR-010**: People without a usable account MUST be able to open a case with its reference and proof that they control an email address with standing on that case — the address a notice on the case was submitted from, the address of a deleted account the decision was about, or the address of an already-joined representative — by entering a 6-digit code sent to that address, using the same verification as the notice form.
- **FR-011**: After verification the browser MUST keep access to that one case, as that one party, for 30 days, after which verification is required again. Access MUST end early when the party is removed from the case.
- **FR-012**: A person MUST be able to join a case as a representative only with an invitation issued to a party of that case, plus their own verified email address. Invitations are delivered with the party's decision message and can be created and revoked from the party's case page. No power of attorney or other document is requested.
- **FR-013**: The represented party MUST be notified when a representative joins, MUST be able to see their representatives, and MUST be able to remove them, which ends the representative's access immediately.
- **FR-014**: Requesting access MUST respond identically whether or not the reference exists and whether or not the address has standing, and code sending and code attempts MUST be rate-limited per address, per case and per requester.
- **FR-015**: Each party, together with their own representatives, MUST have one conversation with the reviewing team per case. Parties MUST NOT be shown the identity, contact details, submissions or evidence of any other party who is not their own representative or the party they represent. The reviewing team sees all of a case's conversations on one page and can answer each.
- **FR-016**: The case page MUST show a party: the Decision panel (decision type, community rule, facts, date, the account concerned and the content concerned as it was when decided), their conversation, their evidence, the case status and outcome. What the Decision panel shows a notice submitter MUST be limited to what concerns the content they reported and the decision taken on it.
- **FR-017**: The facts and content shown to parties MUST NOT include who flagged or reported the content, internal moderation notes, or any other party's personal data.
- **FR-018**: Every access rule in this section MUST be enforced by the platform on every request for case data — pages, conversation, evidence, uploads, case file, notifications and live updates — and not only by what the interface displays.

**Filing and evidence**

- **FR-019**: An appeal MUST include a written explanation of 50 to 20,000 characters and MAY include up to 10 evidence items per party per case: uploaded files, links to other websites, and links to posts or topics on this forum.
- **FR-020**: A link to this forum MUST become an evidence card capturing the post's author, date, category and full text as they are at submission time (for a topic link, its first post), so the card is unaffected by later edits, hiding or deletion.
- **FR-021**: An evidence card MUST show post content to parties only when the party who submitted the link was allowed to see that post at submission time, judged by their ordinary read access as a member or visitor. Otherwise parties see only that a link to unavailable content was submitted. Submitting a link MUST never reveal to anyone content, authorship or existence of a post they are not otherwise allowed to see.
- **FR-022**: Reviewers MUST see an evidence card's content only where their own permissions allow them to see the linked post; otherwise they see that it exists and can ask an admin or appeals group member to look.
- **FR-023**: Parties MUST see their own evidence in the conversation as the reviewer will see it, subject to FR-021.
- **FR-024**: Links to other websites MUST appear as ordinary links with the usual preview. Uploaded evidence MUST follow the site's existing file type and size rules and MUST be retrievable only by people who can see that conversation.
- **FR-025**: Parties MUST be able to post in their conversation while the case is open or under review; once it is decided the conversation is read-only. Posting and uploading MUST be rate-limited for all parties.

**Suspended members and appeal mode**

- **FR-026**: A suspended member who has an open case or a decision about them still inside its appeal window MUST be able to sign in with any sign-in method available to their account. Only the suspension refusal is lifted: every other sign-in check (credentials, second factor, account activation and approval, site access restrictions) applies unchanged.
- **FR-027**: While suspended, such a member is in **appeal mode**: they MUST be able to use My appeals and their own case pages, including the composer, uploads, drafts and notifications for their case conversations, and to sign out.
- **FR-028**: In appeal mode the platform MUST refuse everything else — reading content that is not public, creating or changing any content outside the member's own case conversations, messaging, chat, reactions, flags, profile and preference changes, invitations, API credentials and any staff or group-based privilege the account holds. This MUST be enforced by the platform for every request and every access channel, not by the layout or navigation alone.
- **FR-029**: In appeal mode the site header, sidebar and navigation MUST be replaced by the appeals layout, and any other page MUST send the member to My appeals.
- **FR-030**: Whether a member is in appeal mode MUST be re-evaluated on each request: it ends when the suspension ends (the session becomes a normal one), when no case is open and no decision is left inside its window (the member is treated as suspended again), or when the member signs out.
- **FR-031**: A silenced member MUST be able to post in their own case conversations.

**Reviewing and outcomes**

- **FR-032**: Reviewers MUST find cases in the review queue under an **Appeals** tab, filterable by status, decision type and age, listing only cases they are eligible to review.
- **FR-033**: When an appeal is filed the case MUST be routed to a reviewing team: decisions about content (post hidden, post removed, no action) taken in a category that has category moderation groups go to those groups when `dsa_appeals_category_moderators` is on; all other cases, and all decisions about an account (silence, suspension, deletion), go to the appeals group (`dsa_appeals_group`, default moderators).
- **FR-034**: A reviewer MUST be able to pick up or decide a case only if, at that moment, they are an admin or a current member of the team the case is routed to, they are not a party to the case, and they did not take the decision under appeal. These conditions MUST be checked again when the decision is submitted.
- **FR-035**: A case routed to a team that includes the decision-maker MUST be assigned to another member; if no other eligible member exists it goes to the appeals group; if none exists there it waits and admins are alerted.
- **FR-036**: Admins and appeals group members MUST be able to reassign a case, never to a person excluded by FR-034.
- **FR-037**: The reviewer case page MUST combine the Decision panel, the case's conversations, the evidence and a case timeline: who flagged, who acted and when, the notes the team wrote on the original review item, assignments, submissions and the outcome. A reviewer MUST be shown on this page only what their own permissions otherwise allow them to see (for example, a category team member is not shown account records or content from outside their remit).
- **FR-038**: A reviewer MUST be able to **Uphold**, **Overturn** or **Modify** (only where a lighter measure is defined) and MUST give a reason, which is sent to all parties. A case is decided exactly once.
- **FR-039**: Outcomes MUST be applied automatically:

  | Decision under appeal | Overturn | Modify |
  |---|---|---|
  | Post hidden | Post is visible again | — |
  | Post removed | Post is restored | Post is restored but hidden |
  | Silenced | Silence ends | Silence ends on a new, earlier date |
  | Suspended | Suspension ends | Suspension ends on a new, earlier date |
  | Account deleted | Outcome recorded; person invited to register again | — |
  | No action (notice) | Content returns to the review queue with the appeal attached | — |

- **FR-040**: An outcome MUST undo or lighten only the effect of the decision under appeal. Where the current restriction on the member or the current state of the content results from a different decision or a later action, it MUST be left in place, the outcome recorded, and the reviewer and parties told what was and was not changed.
- **FR-041**: Applying an outcome MUST be retried for up to 24 hours. The case shows "Outcome applied" once it succeeds; if it does not, the case shows that it is not applied and admins are alerted.
- **FR-042**: Parties MUST be told the outcome and the reason — members by notification, everyone else by email — and a successful appellant MUST NOT be told a restriction is lifted before it is.

**Protecting moderators**

- **FR-043**: Everything a party receives or can retrieve about a case — pages, conversation posts and their edit history, notifications, emails, live updates, the case file — MUST be attributed to "the <site> moderation team" (or "<Category> moderation team" for a category team) and MUST NOT reveal who took the original decision, who flagged, who is assigned, who replied or who decided.
- **FR-044**: Reviewer activity in a case MUST NOT appear anywhere outside the case that would let it be linked to the reviewer (for example in their public activity or in search).
- **FR-045**: Case conversations MUST be reachable only through the case page and MUST NOT appear in topic lists, search, feeds, digests or any member's public activity.

**Case file, messages and transparency**

- **FR-046**: Any party MUST be able to download a case file at any time containing what that party is entitled to see: the Decision panel, the party-visible case events (filed, party joined, evidence added, decided, applied), the outcome and reason, and their conversation. It MUST NOT contain the reviewer timeline's internal entries (flaggers, moderator and reviewer names, internal notes, assignments) or another party's material. Reviewers can obtain the full record from the reviewer page.
- **FR-047**: Parties without an account MUST receive new-reply emails at most once an hour per case, with a link back to the case and a way to stop them.
- **FR-048**: A public appeals register MUST list every recorded decision with: reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision; filterable by year and outcome; covering all years; containing no usernames, email addresses, content or links to content. It is available when `dsa_appeals_register_enabled` is on.
- **FR-049**: Admins MUST be able to export the register data as CSV; nobody else can.
- **FR-050**: The admin dashboard MUST show appeals filed, share overturned and median days to decision, by decision type.
- **FR-051**: The staff action log MUST record each appeal decision (reviewer, case, outcome), each applied outcome (case, action taken) and each reassignment. The case timeline MUST record filing, parties joining and being removed, evidence added, assignment, decision and application.

**Configuration and rollout**

- **FR-052**: The feature MUST be controlled by admin-only settings: `dsa_appeals_enabled` (off by default; effective only with `dsa_reporting_enabled`), `dsa_appeals_group` (default moderators), `dsa_appeals_category_moderators` (default on), `dsa_appeal_window_days` (default 180, minimum 180) and `dsa_appeals_register_enabled` (default on).
- **FR-053**: Sites that have set an appeal email address but not enabled appeals MUST see an admin notice suggesting they enable appeals; while appeals are off, today's appeal email line is unchanged.
- **FR-054**: The case page MUST link to out-of-court dispute settlement information when the site has configured it.
- **FR-055**: Pages for parties without an account MUST be shown in the visitor's browser language where a translation exists, otherwise in the site's default language.

### Key Entities *(include if feature involves data)*

- **Statement of reasons (decision)**: The existing record of a moderation decision taken from the review queue, extended with a case reference and a last day to appeal. Links to the review item it came from, the content and the account concerned. Now also recorded for "no action" on a notice.
- **Appeal case**: One per appealed decision. Status (open, under review, decided), the team it is routed to, the assigned reviewer, who decided, outcome (upheld, overturned, modified), reason, any modified end date, and when the outcome was applied.
- **Party**: A participant in a case: affected member, notice submitter or representative. Identified by an account or a verified email address; a representative is tied to the party they act for.
- **Representative invitation**: A revocable, hard-to-guess token belonging to one party of one case that lets a person join as that party's representative.
- **Case access**: A time-limited (30 days) grant tying one browser to one party on one case.
- **Case conversation**: The exchange between one party (with their representatives) and the reviewing team on a case; holds the appeal, replies, uploads and evidence.
- **Evidence card**: A snapshot of a forum post taken when a party submitted a link to it, with the record of whether the submitter was entitled to see it.
- **Case event / timeline**: The ordered history of the decision and the case; has a full reviewer view and a restricted party view.
- **Appeals register entry**: The public, de-identified view of a decision and its appeal status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of decisions recorded while appeals are enabled carry a unique case reference, and 100% of their decision messages to the person concerned include the reference and an appeal link.
- **SC-002**: A member can go from their decision message to a filed appeal in under 5 minutes, without contacting anyone.
- **SC-003**: Median time from filing to decision is under 5 days on design-partner sites, and at least 90% of appeals are decided within 14 days.
- **SC-004**: Reviewers no longer need to reconstruct a case: time spent identifying the decision an appeal refers to drops from about 6 minutes to under 1 minute per appeal.
- **SC-005**: At least 99% of overturned or modified outcomes are applied without any manual step by a reviewer, within 1 minute of the decision.
- **SC-006**: Appeal emails to the configured appeal address fall by 80% on sites that enable appeals within three months of enabling.
- **SC-007**: In testing, no party-facing surface (case page, conversation, notification, email, case file, live update) reveals the identity of a flagger, the original decision-maker or a reviewer, in 100% of test cases.
- **SC-008**: In testing, 0 cases are decided by the person who took the decision under appeal, across every route to deciding a case.
- **SC-009**: In testing, a member in appeal mode can complete an appeal end to end, and 100% of attempted actions outside their own cases are refused, including attempts that bypass the appeals layout.
- **SC-010**: In testing, a person who holds only a case reference obtains no non-public information about the case in 100% of attempts, and no evidence submission discloses content the submitter could not already see.
- **SC-011**: An admin can produce the appeal figures for the yearly transparency report (appeals filed, outcomes, days to decision, by decision type) in under 2 minutes.
- **SC-012**: Support tickets about suspended members being unable to appeal, where appeals go, and appeal statistics fall by at least 75% among sites that enable appeals.

## Assumptions

**Decisions taken where the PRD was open, silent or in conflict with its own goals.** Nobody was available to confirm these; each is the conservative reading and should be confirmed with the PM (Annika Brandt), the eng lead (Tomás Oyelaran) and the Trust & Safety advisor (Rafael Duarte) before planning is finalised.

- **A reference plus any verified email is not enough to join a case (changes PRD FR-8, Flow C).** References are short, sequential and printed in the public register, so "reference + any email you control" would let anyone read any member's moderation file, including removed content. Representatives therefore need an invitation that only a party holds. The partners' actual ask — no power of attorney, no paperwork, the member simply forwards the decision email — is kept, because the invitation travels with that email.
- **Parties do not share one conversation (changes PRD FR-9).** A single shared thread would show a reported member who reported them (and the reporter's email), and show a reporter the member's personal submissions. Each party and their representatives share one conversation with the team; the reviewer still works from one case page. In the common case (one appellant plus representatives) this is identical to the PRD.
- **The party case file is not the reviewer timeline (changes PRD §9).** The reviewer timeline names flaggers and moderators and includes internal notes, which goal G4 says no party may ever learn. Parties get a complete record of what they are entitled to see; "both sides hold an identical record" is read as identical for everything visible to the party.
- **Evidence cards respect what the submitter may see (changes PRD §7.5).** Capturing any linked post regardless of deletion or access would let a party read personal messages, restricted categories or deleted posts by linking to them. Cards still preserve posts that are changed or removed *after* submission, which covers the "look at the post I was replying to" case when that post was visible to the appellant; when it was already removed, the reviewer can see it under their own permissions.
- **Appeal mode is enforced by the platform, not the layout (tightens PRD §7.2).** The PRD describes an ordinary signed-in session with a client-side layout switch and route guard. The requirement here is that a suspended member's session can do nothing but appeal, whatever requests it sends, that staff roles confer nothing in appeal mode, and that eligibility is re-checked on every request rather than only at sign-in.
- **Account decisions are reviewed by the appeals group, not category teams (narrows PRD §7.3).** Routing by the flagged post's category would let a category moderator end or shorten a site-wide suspension or silence — something they cannot do today — because outcomes are applied automatically. Category teams hear appeals about content decisions in their category, which is what Northfield asked for.
- **Independence is checked when deciding, for everyone (tightens PRD FR-18, §10).** The decision-maker is excluded at decision time, not only at assignment, and the admin override in the permissions table does not extend to an admin who took the decision. Parties to a case are excluded from reviewing it as well.
- **Outcomes only undo the decision under appeal (adds to PRD FR-20).** Account restrictions are stored once per member, not per decision, so overturning an old or expired decision must not lift a restriction imposed by a newer one.
- **Evidence uploads are confidential to the case**, since they often contain personal screenshots, and a case conversation must not become public file hosting for a suspended account.
- **Who may file.** The affected member (or their representative) files against hidden, removed, silenced, suspended and deleted decisions; the notice submitter (or their representative) files against "no action". A notice submitter on a restrictive decision is a party who is told the outcome and may send the team a statement, but the outcomes available are those in the table (uphold, overturn, lighter measure).
- **Post authors are not parties to "no action" cases**; they hear about it only if the content returns to the review queue and a new decision is taken.
- **Deleted accounts.** The address the account had when it was deleted is kept, for the appeal window only, solely so its former holder can reach the case.
- **One appeal per decision, final in-product.** Parties can post as often as they need while the case is open; once decided the conversation closes.
- **Pre-existing decisions.** Decisions that have a statement of reasons and are inside the window are appealable from day one (via backfill), including ones taken before appeals were enabled; decisions with no statement are not.
- **Register on private sites.** On sites that require sign-in to read, the register also requires sign-in; on public sites it is public. Admins can turn it off entirely.
- **Open question 1 (register scope):** all years, filterable by year.
- **Open question 2 (language):** accountless pages follow the browser language, falling back to the site default.
- **Open question 3 (extending the 14-day target):** not in v1; 14 days is a measured target, not an enforced deadline.
- **Open question 4 (Article 21 links):** admin-configured text/links shown on the case page; nothing is shown when not configured. A fixed list can replace it once counsel advises.
- **The appeals group is a deliberate delegation.** Whoever an admin places in `dsa_appeals_group` may decide any appeal, including account decisions.
- **Existing behaviour reused as-is:** the 6-digit email verification used by the notice form (30-minute codes, limited attempts), existing upload limits, existing notification and email delivery, and existing review-queue permissions.
- **Out of scope for v1:** out-of-court dispute settlement beyond a link, appeals of chat-message decisions, restoring deleted accounts, AI-assisted triage, and decisions that were never taken from the review queue (and so have no statement of reasons).
- **Dependencies:** `dsa_reporting_enabled` and the statements of reasons, notice form and email verification introduced in October 2026. Beta with design partners is planned for 8 Feb 2027 and GA for 6 Apr 2027.
