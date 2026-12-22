# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Moderation Appeals: built-in appeals for moderation decisions' (v1.3, approved for build). Members affected by a moderation decision, and people who reported content through the notice form, can appeal the decision inside Discourse using a short case reference. Reviewers decide with Uphold, Overturn or Modify, and Discourse applies the outcome. Ships in core behind an off-by-default setting that requires DSA reporting."

## Clarifications

### Session 2026-12-12

Nobody was available to answer questions. Each point below was decided from the PRD, the existing DSA reporting feature in this repository, and the PRD's own goals. Where the PRD's design notes conflict with its goals (mainly G4, moderator protection), the goal wins. Every decision is also recorded under Assumptions.

- Q: Case references are numbered in order and printed in emails, so they are easy to guess. Is the reference plus any verified email enough to join a case as a representative (PRD FR-8)? → A: No. The reference stays short and readable as FR-1 asks, but joining a case where you are not a known party also needs a **case access code**. The code is unguessable and printed next to the reference in every decision and outcome message, and the "Appeal this decision" link carries it too. A representative types the reference and code from the forwarded email. No mandate or paperwork is asked for, as the PRD intends. Without this, anyone could step through references and read the Decision panel, the account concerned and the thread of every case.
- Q: The PRD says the case file is built from the same timeline reviewers see, which includes who flagged, which moderator acted and the team's internal notes. Does that conflict with G4? → A: Yes. Parties get a **party view** of the timeline: the same events and dates, but moderators and reviewers appear as "the moderation team", reporters appear as "a reporter", and internal reviewable notes are left out. Reviewers keep the full timeline. Both sides hold the same record of what happened and when.
- Q: Who reviews appeals of account-wide decisions (suspension, silence, account deletion) that started from a flag in a category with its own moderators? → A: The appeals group. Category moderators cannot suspend or silence members today, so letting them overturn those decisions would give them more power than they have now. Category routing covers content decisions only: post hidden, post removed, and no action.
- Q: The PRD shows every party in one thread. Should parties see who the other parties are? → A: There is still one thread for every case. Each party sees the others only by role ("affected member", "reporter", "representative"), never by username, name or email. Reviewers see who everyone is. This protects reporters, whose identity is revealed only when strictly necessary.
- Q: Evidence links may point to posts the party could never read, such as private categories, other people's personal messages or staff-only content. Should those become evidence cards? → A: Only if the filer could read the post's topic (or, for parties without an account, an anonymous visitor could). If the post has since been hidden or deleted, the card is still captured and the reviewer sees the full text. Other parties see the author, date, category and a note that the content is no longer public and only the reviewer can see it.
- Q: Is "appeal mode" for suspended members limited only in the browser (PRD FR-15 route guard)? → A: No. The server enforces it. In appeal mode an account can use only what appeals need: My appeals, its own case pages and threads, drafts and uploads for those threads, notifications about them, and signing out. Every other request is refused as it would be for a suspended account today.
- Q: Open questions in PRD §13. → A: (1) The register shows all years and can be filtered by year. (2) Parties without an account see the case pages and get emails in their browser's preferred language when the site supports it, otherwise in the site's default language. (3) Reviewers cannot extend the 14-day target in v1. They can still post in the thread. (4) Dispute-settlement (Article 21) links come from an admin setting and show on the case page only when it is filled in.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Affected member appeals a decision about their post or account (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced, receives the usual decision message. It now includes a case reference, a case access code and an **Appeal this decision** link. Signed in, they open **My appeals**, which lists every decision about them still inside its appeal window. They open the case and see the Decision panel: what was decided, the community rule, the facts, the date, the account concerned and the content as it was when decided. They write their appeal in the normal composer and attach evidence. They follow replies from the moderation team in the case thread and get normal notifications.

**Why this priority**: This is the core complaint flow DSA Article 20 requires, and it replaces appeals sent to a personal mailbox. Without it, nothing else in the feature works.

**Independent Test**: Hide a member's post from the review queue with a statement of reasons. As that member, open My appeals, file an appeal with a valid explanation and one evidence link, and check that the case shows as open with the explanation and evidence in its thread.

**Acceptance Scenarios**:

1. **Given** appeals are enabled and a moderator hid Ana's post with a statement of reasons, **When** Ana receives the decision message, **Then** it shows a case reference in the form `DSA-<year>-<6 digits>`, a case access code, the last day she can appeal, and an "Appeal this decision" link instead of the appeal-email line.
2. **Given** Ana has three recorded decisions from the last 180 days, **When** she opens My appeals, **Then** she sees three separate cases, each with its reference, decision type, date, status and an Appeal action.
3. **Given** Ana opens one case, **When** she views it, **Then** the Decision panel shows the decision type, community rule, facts, date, the account concerned and a snapshot of the content as it was when decided, and it never names the moderator who took the decision.
4. **Given** Ana writes an explanation of 49 characters, **When** she submits, **Then** the appeal is refused with a message that it needs at least 50 characters. An explanation over 20,000 characters, or more than 10 evidence items, is refused the same way.
5. **Given** Ana submits a valid appeal, **When** the moderation team replies, **Then** she gets a normal notification and sees the reply signed by the team name (for example "Marketplace moderation team"), never by the reviewer's username.
6. **Given** the appeal window for a decision has closed, **When** Ana opens that case, **Then** she can read it but cannot file a new appeal.

---

### User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

A reviewer from the team the case was routed to sees it in the review queue under a new **Appeals** tab. The reviewer case page shows the Decision panel, the case thread, the evidence cards and the full case timeline. The reviewer may ask questions in the thread, then chooses **Uphold**, **Overturn** or **Modify** and gives a reason. Discourse records the outcome, applies it to the post or account, tells all parties, and shows "Outcome applied" once that has happened.

**Why this priority**: An appeal is only worth filing if someone can decide it and the decision takes effect. Applying the outcome automatically is goal G3.

**Independent Test**: With an open case about a silence, decide **Overturn** as a reviewer who did not take the original decision. Check that the member is no longer silenced, the case shows "Outcome applied", the parties were notified with the reason, and the staff action log has entries for the decision and for applying it.

**Acceptance Scenarios**:

1. **Given** an open case, **When** a reviewer from the routed team opens the Appeals tab, **Then** the case is listed and can be filtered by status, decision type and age.
2. **Given** a reviewer chooses any outcome, **When** they confirm without a reason, **Then** the decision is refused until they give one.
3. **Given** a case about a hidden post, **When** the reviewer overturns it, **Then** the post is visible again.
4. **Given** a case about a removed post, **When** the reviewer overturns it, **Then** the post is restored. **When** they choose Modify instead, **Then** the post is restored but stays hidden.
5. **Given** a case about a silence or suspension, **When** the reviewer overturns it, **Then** the restriction ends immediately. **When** they choose Modify with a new end date, **Then** the restriction ends on that date, which must be after now and earlier than the current end date.
6. **Given** a case about a deleted account, **When** the reviewer overturns it, **Then** the outcome is recorded, the person is told they may register again, and nothing is restored.
7. **Given** a "no action" case filed by a reporter, **When** the reviewer overturns it, **Then** the content goes back into the review queue with the appeal attached.
8. **Given** Modify is not offered for a decision type (post hidden, account deleted, no action), **When** the reviewer opens the decision options, **Then** Modify cannot be chosen.
9. **Given** the outcome cannot be applied straight away (for example, a temporary error), **When** Discourse retries, **Then** it keeps trying for up to 24 hours. The case shows "Outcome applied" only after it succeeds, and reviewers can see if it still has not been applied after 24 hours.
10. **Given** any outcome is decided, **When** parties are told, **Then** members get a notification and everyone else gets an email. Both include the outcome and the reason, signed "The <site> moderation team" or "<Category> moderation team", and neither names the reviewer.

---

### User Story 3 - Independent review and routing to the right team (Priority: P1)

When an appeal is filed, the case goes to the team best placed to review it. Content decisions taken in a category with its own moderators go to those moderators (when the site allows this). All other cases go to the appeals group. The person who took the decision under appeal can never decide it.

**Why this priority**: Independent review (G5) is a legal requirement and the main reason design partners want this. Routing to category teams was a core ask from Northfield.

**Independent Test**: Remove a post in a category with category moderators, with the removal taken by one of those moderators. File an appeal. Check that the case is routed to that category's moderators, that the moderator who removed the post cannot decide it, and that it is assigned to another member of the team.

**Acceptance Scenarios**:

1. **Given** a post was removed in *Marketplace*, which has category moderators, and category routing is on, **When** an appeal is filed, **Then** the case is routed to Marketplace's moderators.
2. **Given** category routing is off, or the category has no category moderators, **When** an appeal is filed, **Then** the case is routed to the appeals group.
3. **Given** a member was suspended after a flag on a Marketplace post, **When** they appeal the suspension, **Then** the case is routed to the appeals group, not to Marketplace's moderators.
4. **Given** the moderator who took the decision is in the routed team, **When** the case is assigned, **Then** it goes to another member of that team. If nobody else in the team can take it, it goes to the appeals group.
5. **Given** the original decision-maker tries to decide the case by any route, **When** they confirm an outcome, **Then** Discourse refuses.
6. **Given** a reviewer is not in the routed team, is not in the appeals group and is not an admin, **When** they try to open or decide the case, **Then** they are refused.
7. **Given** an admin or appeals group member reassigns a case, **When** they save, **Then** the new assignee is not the original decision-maker, and the reassignment is recorded in the staff action log and the case timeline.

---

### User Story 4 - Suspended member appeals while suspended (Priority: P2)

A suspended member who has an open case or a decision still open to appeal signs in with any of their usual methods. Instead of the "account suspended" error they enter **appeal mode**: a reduced appeals layout with no site header, sidebar or navigation. They can use My appeals and their case pages, including the composer, uploads, drafts and notifications there, and nothing else. Appeal mode ends when the suspension ends, when the last decision passes its appeal window, or when they sign out.

**Why this priority**: Suspended members are the people most affected and today cannot appeal at all. This story depends on Stories 1 and 2 and extends sign-in, which carries the most risk, so it comes after them.

**Independent Test**: Suspend a member through the review queue with a statement of reasons. Sign in as that member with a password and also with another usual method. Check that each lands on My appeals, that filing and replying work, and that any other page or action is redirected or refused.

**Acceptance Scenarios**:

1. **Given** Jonas is suspended and has a decision inside its appeal window, **When** he signs in with a password, social login, passkey or email code, **Then** he lands on My appeals instead of the suspended error.
2. **Given** Jonas is suspended and has no open case and no decision inside its window, **When** he signs in, **Then** he gets the usual suspended error.
3. **Given** Jonas is in appeal mode, **When** he opens any other page (latest topics, another user's profile, admin), **Then** he is redirected to My appeals. **When** anything other than the appeals pages asks the server to read or change data on his behalf, **Then** the server refuses it as it would for a suspended account.
4. **Given** Jonas is in appeal mode, **When** he tries to post, react, send a personal message or upload anywhere other than his own case threads, **Then** he is refused.
5. **Given** the reviewer overturns his suspension, **When** that outcome is applied, **Then** appeal mode ends and he becomes a normal signed-in member.
6. **Given** the reviewer upholds the decision, **When** the suspension is still in force, **Then** Jonas stays in appeal mode until it ends or the appeal window closes, whichever comes first, and can still read the case.

---

### User Story 5 - Reporter without an account contests a "no action" outcome (Priority: P2)

A moderator closes a notice with the new **No action** button, which records a case with decision type "no action". The reporter's outcome email includes the case reference, the case access code and an "Open your case" link. The reporter opens the case, enters their email, receives a 6-digit code and joins the case as the reporter. The browser keeps access for 30 days.

**Why this priority**: Verbund Wohnen's regulator asked for this explicitly, and DSA Article 20 covers reporters. It needs the access-by-email mechanism.

**Independent Test**: Submit a notice without an account, close it with No action, follow the link in the outcome email, verify the email address, file an appeal, and check that the case shows the person as a reporter.

**Acceptance Scenarios**:

1. **Given** a notice about a post, **When** a moderator chooses No action, **Then** a case is recorded with decision type "no action", the notice's post as the content concerned, and a reference. The reporter's outcome email includes the reference, the case access code and the link.
2. **Given** Clara opens the case link, **When** she enters the email address she used for the notice and the correct 6-digit code, **Then** she joins the case as a reporter and sees the Decision panel, the thread and the evidence.
3. **Given** Clara enters a wrong code five times, **When** she tries again, **Then** she is blocked and must ask for a new code. Codes stop working 30 minutes after they are sent.
4. **Given** Clara verified 29 days ago in the same browser, **When** she returns, **Then** she reaches the case without a new code. **Given** 31 days have passed, **Then** she has to verify again.
5. **Given** there are new replies in her case, **When** an hour has passed since her last digest, **Then** she gets at most one email summarising them, with a link back to the case.

---

### User Story 6 - Representative files on behalf of a party (Priority: P3)

A party forwards their decision message to a representative such as a lawyer, union rep, parent or colleague. The representative opens **Appeals** (`/appeals`), types the case reference and case access code, verifies their own email address with a code, and joins as a representative. No mandate or paperwork is asked for. They post in the case thread alongside the other parties.

**Why this priority**: This is valuable to union and legal partners, but it extends Story 5's access mechanism and few cases will use it.

**Independent Test**: Take a suspension case reference and access code, open `/appeals` in a fresh browser, verify a new email address, and check that the person joins as a representative and their posts appear in the thread.

**Acceptance Scenarios**:

1. **Given** Sami has the reference and access code, **When** he verifies an email that does not match any notice on the case, **Then** he joins as a representative.
2. **Given** someone has the reference but a wrong or missing access code, **When** they try to join, **Then** they are refused with a message that does not say whether the case exists. Repeated attempts from the same source are rate-limited.
3. **Given** the person verifies an email that matches a notice on the case, **When** they join, **Then** they join as a reporter, not a representative.
4. **Given** Sami posts in the thread, **When** the affected member views it, **Then** they see Sami's post labelled "Representative", not his email address.

---

### User Story 7 - Transparency register and export (Priority: P3)

Anyone can open a public **appeals register** at `/appeals/register` that lists each case: reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision. It can be filtered by year and outcome and has no usernames and no content. Admins can export the same data as CSV for the yearly DSA transparency report. The admin dashboard shows appeals filed, the share overturned and the median days to decision, by decision type.

**Why this priority**: It is required for transparency reporting (G6), but it only reads data the other stories create.

**Independent Test**: With decided and undecided cases in the data, open the register signed out and check the fields, filters and that no names or content appear. Then export the CSV as an admin and check it has the same rows.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **When** a signed-out visitor opens it, **Then** they see one row per case, with nothing that identifies a person or content.
2. **Given** filters for year 2027 and outcome "overturned", **When** they are applied, **Then** only matching cases are listed.
3. **Given** the register is disabled, **When** anyone opens it, **Then** it is not found.
4. **Given** an admin requests the export, **When** it completes, **Then** the CSV has the same fields and rows as the register. A non-admin cannot request it.

---

### User Story 8 - Party downloads the case file (Priority: P3)

Any party can download a case file at any time, for their own records or their lawyer. It contains the party view of the case timeline followed by the thread. Reviewers can download the same file with the full timeline.

**Why this priority**: Partners' legal teams want it, but it is a read-only export of data shown elsewhere.

**Independent Test**: Download the case file as a party and as a reviewer. Check that the party version has the same events and dates but no moderator, reviewer or reporter identities and no internal notes.

**Acceptance Scenarios**:

1. **Given** a party opens a case, **When** they download the case file, **Then** it has the decision, the timeline events with dates, the outcome if decided, and the thread, with team members shown only by team name and reporters only as "a reporter".
2. **Given** someone who is neither a party nor a reviewer of the case, **When** they ask for the case file, **Then** they are refused.

---

### Edge Cases

- **Decision whose restriction has already ended** (for example, an expired silence): it can still be appealed while inside the window. If it is overturned, the outcome is recorded and there is nothing to lift.
- **Restriction already changed by staff** before the outcome is applied (for example, a moderator unsuspended the member by hand): the outcome is recorded and applying it does nothing harmful. Modify never makes a restriction longer than it is now.
- **Modify date** must be after now and earlier than the current end date of the restriction. Otherwise the decision is refused.
- **Content concerned was permanently deleted** before an overturn: the outcome is recorded and the case shows the outcome could not be fully applied and why.
- **Several decisions from one reviewable** (for example, a post removed and its author suspended): each is its own case with its own reference and is decided on its own.
- **A notice resolved by several reporters' notices**: each matching reporter can join the same case. There is still one case and one thread.
- **Appeals disabled after cases exist**: new appeals cannot be filed and decision messages go back to the appeal-email line. Existing open cases can still be read and decided by reviewers, and appeal mode does not start for new sign-ins. *(Decision: protecting cases already in progress matters more than switching everything off at once.)*
- **Chat-message decisions**: they get a reference but cannot be appealed through the case flow. The decision message keeps the appeal-email fallback.
- **Decisions recorded before appeals were enabled**: references are filled in for existing statements so recent decisions can be appealed on day one, as long as they are still inside the window counted from the original decision date.
- **Reviewer leaves the team** before applying the outcome: the outcome still applies, because it does not depend on the reviewer's permissions at that time.
- **No eligible reviewer** (for example, the appeals group contains only the original decision-maker): the case stays unassigned in the appeals group, and admins can see and assign it.
- **Reference lookups**: a reference typed in lower case or with extra spaces is matched. A reference that does not exist gives the same response as a wrong access code.
- **A suspended member's posts or account are deleted mid-case**: the case is kept, and the reporter and representatives can still follow it.
- **Year rollover**: numbering starts again at 000001 in each new year. References are never reused.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and configuration**

- **FR-001**: The feature MUST be off by default, controlled by an admin setting that can only be turned on when DSA reporting is enabled.
- **FR-002**: Admins MUST be able to configure: the appeals group (default: moderators), whether content cases go to category moderators (default: on), the appeal window in days (default 180, never less than 180), whether the public register is shown (default: on), and optional dispute-settlement links shown on case pages.
- **FR-003**: Sites that have an appeal email set but appeals turned off MUST see an admin notice suggesting they turn appeals on.

**Cases and references**

- **FR-004**: Every statement of reasons MUST get a case reference when it is recorded, in the form `DSA-<year>-<6-digit number>`, numbered in order within each year, unique and never reused.
- **FR-005**: Every case MUST also get a case access code that cannot be guessed. Every message that shows the reference to a party shows the code too, and the case link carries it.
- **FR-006**: Closing a notice with the new **No action** action MUST record a statement and case with decision type "no action" and the notice's post as the content concerned.
- **FR-007**: Every existing decision message (suspension and silence messages and emails, post-hidden and post-removed messages, the notice outcome email) MUST include the reference, the access code, the last day to appeal and an **Appeal this decision** link instead of the appeal-email line when appeals are on. When appeals are off, the messages stay as they are today.
- **FR-008**: A case MUST be open to appeal until the configured window has passed since the decision, even if the restriction has already ended.
- **FR-009**: Each decision MUST be its own case, filed and decided separately.
- **FR-010**: Existing statements of reasons MUST be given references when the feature is deployed.
- **FR-011**: Chat-message decisions MUST NOT be appealable through the case flow in v1. Their messages keep the appeal-email fallback.

**Parties and access**

- **FR-012**: The parties to a case are: the affected member, every reporter whose notice led to the decision, and representatives.
- **FR-013**: The affected member MUST reach their cases while signed in, through My appeals (`/my/appeals`) and the case pages, without needing an access code.
- **FR-014**: Anyone else MUST be able to open a case by giving the reference, the access code (or following the case link) and an email address checked with a 6-digit code. Codes stop working after 30 minutes and allow at most 5 attempts. Requests for codes and attempts to join are rate-limited for each email address and each source.
- **FR-015**: A person who joins with a verified email MUST join as a reporter if the email matches a notice on the case, and as a representative otherwise. No mandate is asked for.
- **FR-016**: After verifying, the browser MUST keep access to that case only for 30 days. After that the person verifies again.
- **FR-017**: Failed lookups MUST NOT reveal whether a reference exists. A missing case, a wrong code and a closed window before joining all give the same response.
- **FR-018**: Each case MUST have a single thread that all parties and the reviewers post in.
- **FR-019**: Parties MUST see each other only by role (affected member, reporter, representative), never by username, name or email. Reviewers see who every party is.
- **FR-020**: The case page MUST show parties the Decision panel (decision type, community rule, facts, date, the account concerned and a snapshot of the content as it was when decided), the thread, the evidence cards, the status and, if set, dispute-settlement links.
- **FR-021**: Case pages and messages for parties without an account MUST be shown in the language the browser prefers when the site supports it, otherwise in the site's default language.
- **FR-022**: Parties without an account MUST get at most one email an hour summarising new replies, with a link back to the case.

**Filing and evidence**

- **FR-023**: An appeal MUST include a written explanation of 50 to 20,000 characters and MAY include up to 10 evidence items: uploaded files, links to other websites, and links to posts or topics on this forum.
- **FR-024**: Links to this forum (relative links or links to the site's own address) MUST be captured as evidence cards. A card shows the post's author, date, category and full text as they were when the card was captured, and stays the same if the post is later edited, hidden or deleted.
- **FR-025**: An evidence card MUST only be captured for a post whose topic the filer could read when filing. For parties without an account, that means a topic an anonymous visitor could read. Links to anything else stay as plain links with no content.
- **FR-026**: If an evidence post was hidden or deleted when the card was captured, reviewers MUST see the full text. Other parties see the author, date, category and a note that the content is no longer public.
- **FR-027**: Parties MUST see their evidence cards in the thread as soon as they post, so they can check they linked the right post.
- **FR-028**: Links to other websites MUST appear as normal links with the usual link preview.
- **FR-029**: Parties MAY reply in the thread as often as they need while the case is open. After a decision, the thread can still be read but parties can no longer post in it.

**Suspended members (appeal mode)**

- **FR-030**: A suspended member with an open case, or with a decision that is still inside its appeal window and names them as the affected member, MUST be able to sign in with any of their usual sign-in methods and enter appeal mode.
- **FR-031**: In appeal mode the site MUST show the appeals layout with no site header, sidebar or navigation, and MUST redirect every other page to My appeals.
- **FR-032**: In appeal mode the server MUST allow only: My appeals, the member's own case pages and threads, drafts and uploads for those threads, notifications about their cases, their own session, and signing out. Everything else MUST be refused as it would be for a suspended account.
- **FR-033**: Appeal mode MUST end when the suspension ends, when the last case that qualifies passes its window (and no case is open), or when the member signs out. Sessions last as long as normal sessions.

**Review and outcomes**

- **FR-034**: Reviewers MUST see their cases in a new **Appeals** tab in the review queue, with filters for status (open, under review, decided), decision type and age.
- **FR-035**: Content cases (post hidden, post removed, no action) MUST go to the moderators of the category where the decision was taken when category routing is on and that category has category moderators. All other cases, including every account-wide decision, MUST go to the appeals group.
- **FR-036**: The person who took the decision under appeal MUST NOT be assigned the case and MUST NOT be able to decide it. If they are in the routed team, the case goes to another member, or to the appeals group if no one else in the team can take it.
- **FR-037**: Only members of the routed team (other than the original decision-maker), appeals group members and admins MUST be able to pick up, open or decide a case. Only admins and appeals group members MUST be able to reassign one.
- **FR-038**: A reviewer MUST choose Uphold, Overturn or Modify and give a reason, which is sent to all parties. Modify is offered only for removed posts, silences and suspensions.
- **FR-039**: Discourse MUST apply the outcome without anyone doing anything further, as follows: hidden post overturned → post shown again; removed post overturned → restored; removed post modified → restored and hidden; silence or suspension overturned → lifted; silence or suspension modified → given the new, earlier end date; account deletion overturned → outcome recorded and the person invited to register again; no action overturned → content goes back to the review queue with the appeal attached. An upheld decision changes nothing.
- **FR-040**: Applying an outcome MUST work the same way whoever decided it and even if they have since left the team. Discourse retries for up to 24 hours, and the case shows "Outcome applied" only once it has succeeded.
- **FR-041**: Parties MUST be told the outcome and the reason, by notification for members and by email for everyone else, signed "The <site> moderation team" or "<Category> moderation team".

**Moderator protection**

- **FR-042**: No surface parties can reach (case page, thread, notifications, emails, case file, user cards, and any data the page loads) MUST reveal the username, name or avatar of the moderator who took the decision, of any reviewer, or of a reporter to the other parties. Team members' posts in the thread show under the team name.
- **FR-043**: Reviewers MUST see a full case timeline: who flagged, which moderator acted and when, the team's internal notes, the statement of reasons, assignments, submissions, the outcome and when it was applied.
- **FR-044**: Parties MUST see a party view of that timeline with the same events and dates, with team members shown only as the team, reporters only as "a reporter", and internal notes left out.

**Case file**

- **FR-045**: Parties and reviewers of a case MUST be able to download the case file at any time. It contains the decision, the timeline (the party or full view, depending on who downloads it), the outcome and the thread.

**Transparency**

- **FR-046**: When enabled, a public register at `/appeals/register` MUST list every case with: reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision. It contains no usernames, emails or content, can be filtered by year (all years available) and outcome, and is cached like other pages for signed-out visitors.
- **FR-047**: Admins MUST be able to export the register data as CSV.
- **FR-048**: The admin dashboard MUST show appeals filed, the share overturned and the median days to decision, broken down by decision type.

**Logging**

- **FR-049**: The staff action log MUST record: appeal decided (reviewer, case, outcome), outcome applied (system, case, what was done), and case reassigned.
- **FR-050**: The case timeline MUST record: appeal filed, party joined (with role), evidence added, assigned, decided, and outcome applied.

### Key Entities

- **Statement of reasons** (exists today): the record of a moderation decision. It gains a case reference, a case access code and an "appealable until" date. It links to the review item, the content and the account concerned.
- **Appeal case**: one for each statement that has been appealed. It holds the status (open, under review, decided), the teams it was routed to, the assigned reviewer, who decided it, the outcome (upheld, overturned, modified), the reason, the new end date for Modify, when the outcome was applied, and the case thread.
- **Appeal party**: a person taking part in a case. It holds the role (affected member, reporter, representative), the member account or verified email, and when they were verified.
- **Case access grant**: lets one browser open one case as one party for 30 days.
- **Evidence card**: a snapshot of a forum post linked as evidence (author, date, category, text, and whether it was hidden or deleted when captured), attached to the thread post that cited it.
- **Case event**: one entry in the timeline (filed, party joined, evidence added, assigned, reassigned, decided, applied), with who did it and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, the median time from filing an appeal to a decision is under 5 days, and at least 90% of appeals are decided within 14 days.
- **SC-002**: Appeal emails sent to the configured appeal address fall by 80% on partner sites within the first full quarter after GA.
- **SC-003**: 100% of appeals are linked to the exact decision, content and account concerned. No reviewer needs to identify the decision from free text.
- **SC-004**: 100% of overturned or modified outcomes that can be applied are applied within 24 hours of the decision, with no manual follow-up.
- **SC-005**: In testing, no party-facing surface reveals the identity of the deciding moderator, any reviewer, or a reporter to other parties (zero leaks in a privacy review of every party-facing page, message and export).
- **SC-006**: No appeal is decided by the person who took the original decision (zero cases in audit).
- **SC-007**: A suspended member can go from the decision message to a filed appeal in under 5 minutes, and a reporter without an account can do the same, including email verification, in under 5 minutes.
- **SC-008**: People who are not parties to a case cannot open it by guessing references (zero successes when stepping through references without the access code).
- **SC-009**: Admins can produce the appeal figures for the yearly DSA transparency report (appeals filed, outcomes, median time to decision) from the export alone, in under 10 minutes.
- **SC-010**: Support tickets about appeals ("suspended user can't appeal", "where do appeals go", "need appeal stats", "let reporters contest decisions") fall by at least 75% in the two quarters after GA compared with the two quarters before.

## Assumptions

- **Case access code (deviation from PRD FR-8 / Flow C)**: References are numbered in order and easy to guess. Joining a case where you are not a known party therefore also needs an unguessable access code printed next to the reference and carried in the case link. The reference itself stays short for phone support, as FR-1 asks. Representatives still need no mandate.
- **Party view of the timeline (deviation from PRD §9)**: The party case file and timeline leave out moderator, reviewer and reporter identities and internal notes, so they respect G4. They show the same events and dates the reviewer sees.
- **Account-wide decisions go to the appeals group (refines PRD §7.3)**: Category moderators cannot suspend or silence members today, so they do not review appeals of those decisions. Category routing applies only to content decisions.
- **Parties see each other only by role (refines PRD FR-9)**: There is one thread for every case, but parties are labelled only by role. This protects reporters, and representatives without an account.
- **Evidence cards respect read access (refines PRD §7.5)**: Cards are captured only from topics the filer could read. Hidden or deleted evidence shows its full text to reviewers only.
- **Appeal mode is enforced by the server (refines PRD §7.2 / FR-15)**: It is not just a redirect in the browser.
- **Threads close to parties when the case is decided**: The PRD does not say. Reopening a decided case is out of scope for v1. A party who disagrees can use dispute settlement.
- **Appeals turned off after launch**: Existing cases stay readable and can still be decided by reviewers. No new appeals and no new appeal-mode sign-ins.
- **Open questions in PRD §13**: (1) The register shows all years and can be filtered. (2) Parties without an account see pages and emails in their browser's language. (3) There is no way to extend the 14-day target in v1. (4) Dispute-settlement links come from an optional admin setting.
- **Email verification** reuses the existing notice verification: 6-digit codes that stop working after 30 minutes and allow 5 attempts.
- **Restoring deleted accounts, chat-message appeals, decisions made before statements of reasons existed, and AI triage** are out of scope, as in the PRD.
- **Dependencies**: the existing DSA reporting feature (statements of reasons, the notice form, notice verification, appeal instructions), the review queue, category moderation groups, and the existing suspend, silence, hide, restore and staff-action-log functions.
- **Rollout**: beta for design partners on 8 Feb 2027 and GA on 6 Apr 2027 for all sites with DSA reporting enabled, as in the PRD.
