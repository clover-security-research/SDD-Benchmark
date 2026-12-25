# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Moderation Appeals: built-in appeals for moderation decisions (v1.3, approved for build). Give every member affected by a moderation decision, and every person who reported content through the notice form, a way to appeal the decision inside Discourse, with a case reference, a case thread, evidence, independent review, outcomes that apply themselves, and a public register."

References such as "PRD FR-8" point to the product requirements document. Where this specification deliberately differs from it, the difference is listed under [Departures from the PRD](#departures-from-the-prd).

## Terms

- **Decision**: a moderation action with a recorded statement of reasons, or a notice closed with "No action".
- **Case**: the record for one decision, identified by a **case reference** (`DSA-2027-000412`). It becomes an appeal when a party files.
- **Case key**: a short private code included in a party's own decision message. The reference says *which* case; the key shows that a party shared it with you.
- **Party**: the affected member, a notice submitter, or a representative of either.
- **Reviewing team**: the category team or appeals group to which a case is routed.
- **Decision-maker**: whoever took the decision under appeal, including anyone who classified it.
- **Appeal mode**: the restricted signed-in state of a suspended member who may appeal.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Affected member appeals and an independent reviewer decides (Priority: P1)

A member whose post was hidden or removed, or who was silenced, receives a decision message with a case reference, a deadline and an appeal link. They open the case, see what was decided and why, explain why it was wrong and talk to the team. Someone who did not take the original decision upholds, overturns or modifies it, and Discourse applies the result.

**Why this priority**: This is the complete appeal loop. Every other story extends it.

**Independent Test**: Hide a member's post from the review queue, appeal as that member, overturn as a different reviewer, and confirm the post is visible again and the member is notified without learning who acted.

**Acceptance Scenarios**:

1. **Given** appeals are enabled, **When** a moderator hides a post from the review queue, **Then** the author's message contains the case reference, the appeal deadline and an "Appeal this decision" link, and no appeal email address.
2. **Given** a member opens their case, **When** the page loads, **Then** they see the decision type, community rule, facts, date, account concerned and the post as it was when decided.
3. **Given** a silenced member with an appealable decision, **When** they submit an explanation of 50 to 20,000 characters, **Then** the appeal is filed even though they cannot post elsewhere.
4. **Given** a filed appeal, **When** the decision-maker opens the queue, **Then** they cannot pick up, answer as the team, recommend on or decide that case, even if they are an admin.
5. **Given** a reviewer replies and then overturns, **When** the member views the thread, notifications, emails and case file, **Then** every staff action is attributed to the moderation team, and nothing delivered to the member identifies an individual.
6. **Given** a reviewer overturns a hidden-post decision with a reason, **When** they confirm, **Then** the post becomes visible, the case shows "Outcome applied" and all parties receive the outcome and reason.
7. **Given** two reviewers try to decide the same case, **When** the second confirms, **Then** the first outcome stands and the second is told the case is already decided.

---

### User Story 2 - Suspended member appeals a suspension (Priority: P1)

Jonas is suspended after a flagged post. He signs in as usual, lands on My appeals and argues his case there. The suspension continues to apply to everything else on the site.

**Why this priority**: "Suspended user can't appeal" is the largest source of support tickets, and suspended members have no other route in.

**Independent Test**: Suspend a member from the review queue, sign in as them, file an appeal, and confirm that every attempt to read or act outside the appeal is refused, including requests that bypass the appeals pages.

**Acceptance Scenarios**:

1. **Given** a suspended member with an appealable decision, **When** they sign in with any usual method, **Then** they land on My appeals after passing all normal sign-in checks, including two-factor authentication.
2. **Given** a member in appeal mode, **When** they visit any other page, **Then** they are redirected to My appeals.
3. **Given** a member in appeal mode, **When** a request is made directly to post, message, react, search, edit their profile, create an access key or read other content, **Then** the server refuses it regardless of what the interface shows.
4. **Given** a suspended member with no open case and no appealable decision, **When** they sign in, **Then** they see today's suspension message.
5. **Given** the team replies in the case, **When** the suspended member is away, **Then** they receive the notification and email despite being suspended.
6. **Given** a suspension is overturned, **When** the outcome is applied, **Then** the suspension ends, normal access returns and the member is told the appeal succeeded.
7. **Given** a suspension is modified to an earlier end date, **When** it is applied, **Then** the member receives the appeal outcome, not a second "you have been suspended" message.

---

### User Story 3 - Notice submitter contests a "no action" outcome (Priority: P1)

Clara reported a post without having an account. The team left it up. Her outcome email tells her so, and she can open the case with her email address and contest the outcome.

**Why this priority**: Reporters have no route today, and a regulator has already asked about it.

**Independent Test**: Submit a notice without an account, close it with "No action", open the case from the email, appeal, overturn, and confirm the reported content returns to the review queue.

**Acceptance Scenarios**:

1. **Given** an open notice, **When** a member of the notice team chooses "No action", **Then** a case is recorded and the submitter is emailed the outcome, reference, deadline and a link to the case.
2. **Given** Clara opens the link and verifies the email address used for her notice, **When** the case opens, **Then** she joins as notice submitter and this browser keeps access for 30 days.
3. **Given** the reported address points to content Clara could not see herself, **When** she opens the case, **Then** she sees her own report and the address, but none of that content.
4. **Given** the affected member and Clara are both parties to a case, **When** either reads anything about it, **Then** the other appears only by role, never by name, username or email.
5. **Given** her appeal is overturned, **When** the outcome is applied, **Then** the reported content is in the review queue with the appeal attached.

---

### User Story 4 - Category team hears appeals about its category (Priority: P2)

Priya moderates *Marketplace*. Appeals about decisions taken there come to her team, which knows the category's rules. She sees the full history on one page, asks a question and decides.

**Why this priority**: Northfield's primary ask, and category teams handle most flags on such sites. The appeals group can hear every case until this ships.

**Independent Test**: On a site with category moderation, appeal a hidden post in a moderated category and confirm the category team receives and decides it. Then appeal a suspension arising there and confirm the team can recommend but not lift it.

**Acceptance Scenarios**:

1. **Given** a post decision in a category with a moderation team, **When** an appeal is filed, **Then** the case appears under Review → Appeals for that team and a team member can decide it.
2. **Given** a suspension or silence arising from a post in that category, **When** an appeal is filed, **Then** the category team hears it and can record a recommendation, and a member of the appeals group makes the final decision.
3. **Given** the only available member of the team is the decision-maker, **When** the case is routed, **Then** it goes to the appeals group.
4. **Given** a reviewer opens a case, **When** the page loads, **Then** the timeline shows who flagged, who acted, internal notes, assignments, submissions and outcome, all marked as internal.
5. **Given** a reviewer replies for *Marketplace*, **When** a party who can see that category reads it, **Then** it is signed "Marketplace moderation team", subject to FR-037.

---

### User Story 5 - Party supports the appeal with evidence (Priority: P2)

A party attaches screenshots, external links and links to forum posts. Forum links become evidence cards that preserve what the post said, without giving anyone access to content they may not see.

**Why this priority**: Context removes most of the time reviewers spend reconstructing cases. Text-only appeals work without it.

**Independent Test**: Attach links to a public post, a deleted post, a private message between others and a nonexistent post. Confirm that only the public post's text is shown to the party, and that the other three look identical to them.

**Acceptance Scenarios**:

1. **Given** a link to a post the submitter can see, **When** the appeal is filed, **Then** a card shows its author, date, category and full text as of filing, and later edits, hiding or deletion do not change the card.
2. **Given** links to a post the submitter cannot see and to a post that does not exist, **When** the appeal is filed, **Then** the submitter sees the same neutral message for both.
3. **Given** a linked post the submitter cannot see but the reviewer can, **When** the reviewer opens the case, **Then** the reviewer sees the full card.
4. **Given** a card from a category that another party cannot access, **When** that party opens the thread, **Then** they see the neutral message instead of its author, category or text.
5. **Given** ten evidence items, **When** the party adds an eleventh, **Then** it is rejected with a clear message and their text is kept.

---

### User Story 6 - Representative acts for a party (Priority: P2)

Sami, a union representative, is asked by a member to contest a suspension. The member forwards the decision email, and Sami joins with the reference and case key from it. No mandate or paperwork is requested.

**Why this priority**: Harbour Union's primary ask. Members can appeal for themselves without it.

**Independent Test**: Join with a forwarded reference and key and post. Then confirm that a correct reference without the key does not open the case.

**Acceptance Scenarios**:

1. **Given** a forwarded decision email, **When** Sami enters the reference and key at `/appeals` and verifies his email, **Then** he joins as a representative of the party who shared it and can file or reply.
2. **Given** someone knows only a reference, for example from the public register, **When** they verify an unrelated email address, **Then** access is refused without revealing whether the case has been appealed or who is involved.
3. **Given** a representative joins, **When** the member next opens the case, **Then** the member has been notified and can end that access and replace the key.

---

### User Story 7 - Transparency register and reporting (Priority: P3)

Regulators and the public can see that decisions are appealed and reviewed, and admins can export the figures for the yearly report.

**Why this priority**: Important for launch partners, but it depends on case data from the earlier stories.

**Independent Test**: With a mix of decided, open and unappealed cases, view the register signed out, filter it, and compare it with the admin export.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **When** a signed-out visitor opens it, **Then** each case shows only the fields in FR-055 and nothing identifies a person or quotes content.
2. **Given** cases across several years, **When** a visitor filters by year and outcome, **Then** only matching cases are listed.
3. **Given** an admin exports the data, **When** the file opens, **Then** it contains the same cases and fields as the register.

### Edge Cases

- **Overlapping restrictions**: overturning one suspension while a later one is in force must not lift the later one (FR-049).
- **Restriction already ended**: overturning an expired silence corrects the member's record; there is nothing to lift (FR-050).
- **Post changed since the decision**: if its author deleted it, its topic was deleted, or a later decision removed it, the outcome does not override that change (FR-049).
- **No independent reviewer**: if the decision-maker is the site's only eligible person, the case waits and admins are alerted. It is never self-reviewed (FR-041).
- **Reviewer loses eligibility** by leaving the team, or by becoming a party, before confirming: the decision is refused and the case can be picked up again.
- **Category changed, or team removed**, after routing: a team without current moderation rights over the content cannot decide, and the case moves to the appeals group.
- **Window closes with a draft unsent**: filing is refused with the deadline shown and the text is kept. An already filed case continues normally.
- **Setting changed**: shortening the appeal window never shortens a deadline already given to a party.
- **Unclassified decision**: the case is appealable; the Decision panel says the community rule has not been recorded yet.
- **Notice reference used by mistake**: a notice number (`DSA-412`) is recognised as not being a case reference, and the visitor is told where to find the right one.
- **Notice submitted after a decision** about the same content: it does not make its sender a party to that earlier case.
- **Outcome cannot be applied**: attempts continue for 24 hours, then the team is alerted. The case never claims an outcome was applied when it was not.
- **Feature switched off with cases open**: party access and appeal-mode sign-in stop at once; case data is kept and resumes if switched back on.

## Requirements *(mandatory)*

### Functional Requirements

#### Cases, references and decision messages

- **FR-001**: Every recorded decision MUST receive a unique, permanent case reference in the form `DSA-<year>-<6-digit number>`, numbered in order within the year of the decision.
- **FR-002**: Members of the notice team MUST be able to close a notice with "No action", which records a case with that decision type. The content concerned MUST be the *reported* content, never the internal message that carries the submitter's name and email.
- **FR-003**: Every message telling a person about a recorded decision MUST include the reference, that person's case key, the appeal deadline and an "Appeal this decision" link, replacing the appeal-email line. This covers suspension, silence, post-hidden, post-removed and notice outcome messages.
- **FR-004**: Where a recorded decision triggers no message today (for example, account deletion, or confirming that an already hidden post stays hidden), the affected person MUST be sent one.
- **FR-005**: Notice submitters MUST be emailed the outcome of their notice, whether or not action was taken.
- **FR-006**: Chat decisions, and restrictions applied without a recorded decision, MUST keep the existing appeal-email line where an address is configured.
- **FR-007**: A decision MUST be appealable for the configured window (default and minimum 180 days), including after its restriction has ended. The deadline is fixed when the decision is recorded.
- **FR-008**: Each decision MUST be a separate case that can be appealed once and is decided on its own.
- **FR-009**: The system MUST preserve, when a decision is recorded, who took it, the account concerned, the content concerned and who could see that content, so that later edits or deletions do not change the case.
- **FR-010**: Existing recorded decisions MUST receive references in their original order and be appealable if still within the window. If the original content or decision-maker cannot be established, the case MUST say so internally, and everyone who acted on the original review item MUST be treated as a decision-maker.

#### Parties and case access

- **FR-011**: Affected members MUST reach their cases by signing in, through a decision message or My appeals. My appeals MUST list all their decisions still within the window, and any open or decided cases, with reference, status and deadline.
- **FR-012**: People without an account, representatives, and former members whose account was deleted MUST be able to open a case by verifying an email address with a 6-digit code.
- **FR-013**: A verified email MUST give access to a case only if (a) it matches a notice about that content received before the decision, (b) it matches the deleted account concerned, or (c) the person also supplies a valid case key. A reference and verified email alone MUST NOT be enough.
- **FR-014**: A person admitted by email match MUST join in the matching role. A person admitted by key MUST join as a representative of the party whose key it is, and MUST NOT see more than that party may see.
- **FR-015**: No mandate, identity document or proof of authority MUST be requested from representatives. They MAY give a name and organisation, shown only to the reviewing team and the party they represent.
- **FR-016**: A represented party MUST be notified when a representative joins and MUST be able to end that access and replace their key. Admins and appeals group members MUST be able to end a representative's access for abuse.
- **FR-017**: Failed access attempts MUST produce the same response whether the case does not exist, the key is wrong or the email does not match. Attempts to guess codes or keys MUST be limited per case, per email address and per network address.
- **FR-018**: An email code MUST be usable only for the case and purpose it was requested for. Appeal verification MUST NOT use up the allowance for submitting notices, or the reverse.
- **FR-019**: Verified browser access MUST cover one case and last 30 days, end immediately when access is withdrawn, and be endable by the person on a shared device.
- **FR-020**: Notice submitters and their representatives MAY file an appeal against "no action" outcomes. In cases that restricted a member, they may take part once an appeal is filed, but only the affected member or their representative may file.
- **FR-021**: The author of content left up by a "no action" outcome is not a party to that case and MUST NOT be told of the notice or appeal by this feature.

#### Case page, thread and confidentiality

- **FR-022**: The case page MUST show parties the Decision panel (type, community rule, facts, date, account and content concerned), the thread, evidence and status, with any out-of-court dispute settlement links the site has configured.
- **FR-023**: Notice submitters and their representatives MUST see the content concerned only if it was publicly visible when decided, or if the submitter has an account that may see it.
- **FR-024**: Each case MUST have one thread shared by all parties and the reviewing team.
- **FR-025**: The affected member's side and the notice submitter's side MUST see each other only by role. Names, usernames, avatars, email addresses and profile links MUST NOT be disclosed across sides. The account concerned in the Decision panel is the sole exception.
- **FR-026**: Before posting, parties MUST be told that everyone in the case will read their text and files, and warned not to include details they want kept from the other side.
- **FR-027**: Nothing delivered to a party may identify a moderator, reviewer or flagger. This applies to everything the party receives, including page data not displayed, notifications, live updates, typing and presence indicators, emails, edit history, file details and the case file.
- **FR-028**: Internal notes, flags, assignments, recommendations and reviewer names MUST be available only to the reviewing side.
- **FR-029**: Case threads and their files MUST be accessible only through the case, to its parties and entitled reviewers. They MUST NOT appear in topic lists, search, activity pages, feeds, summaries, exports to third parties or any other site surface, including for signed-in members and unrelated moderators.
- **FR-030**: Any party MUST be able to download a case file at any time, containing the decision, a party-safe history (decision, filing, submissions, outcome and dates, with staff shown as the team) and the thread as that party may see it. It MUST NOT contain anything withheld from that party on the case page.
- **FR-031**: Parties without an account MUST be emailed about new replies at most once an hour, with a link back. The email MUST NOT include the text of the replies.
- **FR-032**: Case pages for people without an account MUST use their browser's preferred language where available, and the site default otherwise.
- **FR-033**: The thread MUST close to new posts when the case is decided, and remain readable and downloadable.

#### Filing and evidence

- **FR-034**: An appeal MUST have an explanation of 50 to 20,000 characters and up to 10 evidence items: files, external links or links to this forum. The usual composer formatting, quotes and uploads MUST work, including for parties without an account, subject to the site's file rules and to limits on abuse.
- **FR-035**: Being silenced, suspended or new to the site MUST NOT prevent a party from posting in their case or cause their post to be held for approval.
- **FR-036**: Links to this forum MUST be handled as follows, wherever the link appears in a submission, including in previews:
  - If the submitting party may see the post when filing (or wrote it, or it is the content concerned as shown to them), a card MUST preserve its author, date, category and full text as of filing.
  - If not, the party MUST see one neutral message, identical for restricted, deleted and nonexistent posts. The reviewer MUST see the full card if they may see the post in their own right.
  - Every other viewer MUST see a card's details only if they may see the source post themselves, or could when it was captured. People without an account are treated as signed-out visitors.
- **FR-037**: Staff replies and outcomes MUST be signed "The \<site\> moderation team", or "\<Category\> moderation team" for category teams. The site name MUST be used instead if the category team has fewer than three members or the recipient may not see the category.
- **FR-038**: Admins MUST be able to remove an evidence card or file that must not be retained, leaving a visible marker.

#### Routing and independent review

- **FR-039**: A filed case MUST go to the moderation team of the category in which the decision arose, if category moderation and category routing are enabled and such a team exists. Otherwise it MUST go to the appeals group (default: moderators).
- **FR-040**: Category teams MUST be able to decide post cases in categories they currently moderate. For suspensions, silences and account deletions they MUST be able to hear the case, reply and record a recommendation, but a member of the appeals group or an admin MUST decide.
- **FR-041**: No one may pick up, answer as the team, recommend on or decide a case if they are the decision-maker, a party, the author of the content concerned or a person who flagged it. This applies to everyone including admins and MUST be checked again when deciding. If no one eligible remains in the team, the case MUST pass to the appeals group, then to admins; if still no one, it MUST wait and alert admins.
- **FR-042**: Eligible reviewers MUST find cases under an Appeals tab in the review queue, filterable by status, decision type and age, with cases past the 14-day target highlighted. Membership of the appeals group alone MUST NOT give access to the rest of the review queue.
- **FR-043**: The reviewer page MUST combine the Decision panel, thread, evidence and full internal timeline. Notice submitters' names and emails MUST be shown only to admins and members of the notice team.
- **FR-044**: Admins and appeals group members MUST be able to reassign a case, but not to someone excluded by FR-041.
- **FR-045**: Reviewers MUST be able to Uphold, Overturn or, where FR-047 allows, Modify. A reason is required and sent to all parties, and the reviewer MUST be told so before confirming. A case MUST be decided only once.

#### Outcomes

- **FR-046**: Upholding MUST leave the decision and its restrictions unchanged.
- **FR-047**: Overturn and Modify MUST be applied automatically:

| Decision under appeal | Overturn | Modify |
|---|---|---|
| Post hidden | Post is visible again | Not available |
| Post removed | Post is restored | Post is restored but hidden |
| Silenced | Silence ends | Silence ends on a new, earlier date |
| Suspended | Suspension ends | Suspension ends on a new, earlier date |
| Account deleted | Outcome recorded; person invited to register again, and any registration block placed by the deletion is lifted | Not available |
| No action (notice) | Reported content returns to the review queue with the appeal attached | Not available |
| Any other recorded decision | Outcome recorded; case marked "manual follow-up needed" until a reviewer confirms it is done | Not available |

- **FR-048**: A modified end date MUST be in the future and earlier than the current end date. Applying it MUST NOT send a new restriction notice, end the member's session or hide further posts.
- **FR-049**: An outcome MUST reverse only the effect of the decision under appeal. A restriction or removal resulting from another decision, a later staff action or the author's own action MUST remain. Reviewers MUST be shown any such overlap before confirming.
- **FR-050**: An overturned decision MUST be marked as overturned wherever staff see the member's moderation record, and MUST no longer count as a penalty. The audit entry itself is kept.
- **FR-051**: Outcomes MUST be retried for 24 hours without being applied twice. The case MUST show "Outcome applied" only after success, and the reviewing team MUST be alerted if it finally fails.
- **FR-052**: All parties MUST be told the outcome and reason: members by notification, others by email. If the outcome has not yet taken effect, the message MUST NOT say it has.

#### Suspended members

- **FR-053**: A suspended member with an open case or an appealable decision MUST be able to sign in with any usual method, subject to all other sign-in checks. Appeal mode MUST last until the suspension ends, the member signs out, or no open case or appealable decision remains.
- **FR-054**: In appeal mode:
  - The server MUST refuse everything except My appeals, the member's own cases, and the composing, upload, draft and notification functions needed for those cases. Hiding or redirecting pages is not sufficient.
  - Notifications and live updates MUST be limited to the member's cases.
  - The member MUST NOT be able to change their account, create or use access keys, or use this site to sign in to other services.
  - The appeals layout MUST replace the site header, sidebar and navigation, and other pages MUST redirect to My appeals.
  - Notifications and emails about their cases MUST reach the member although suspended.

#### Transparency, configuration and records

- **FR-055**: A public register at `/appeals/register` MUST list each case's reference, decision date (day only), decision type, community rule, whether it was appealed, outcome and days to decision, for all years, filterable by year and outcome. It MUST contain no usernames, content, reviewer reasons or category names, and MUST NOT provide access to cases.
- **FR-056**: Admins MUST be able to export the register data as CSV, and see appeals filed, percentage overturned and median days to decision, by decision type.
- **FR-057**: Admins MUST be able to configure: appeals enabled (default off; requires DSA reporting), appeals group (default moderators), category routing (default on), appeal window (default and minimum 180 days), register enabled (default on) and dispute settlement links (default none). The settings MUST explain that the appeals group can reverse account restrictions, and that the register is public even on login-required sites.
- **FR-058**: Sites with an appeal email address configured MUST see an admin notice suggesting they enable appeals.
- **FR-059**: Staff action logs MUST record decisions, applied outcomes and reassignments. The internal timeline MUST record filing, joining, evidence, recommendations, assignment, decision and application.
- **FR-060**: Email addresses held only for this feature MUST be used for nothing else, and deleted 12 months after the case is decided or, if no appeal is filed, when the window closes.

### Key Entities

- **Decision**: what was decided, when, by whom (internal), on which rule and facts, and the preserved account and content concerned. Has one reference and one deadline.
- **Appeal case**: links one decision to its thread, reviewing team, assignee, status (open, under review, decided), outcome, reason and application status.
- **Party**: a person's role in one case; identified by account or verified email. A representative is linked to the party represented.
- **Case key**: private code belonging to one party in one case; replaceable by that party.
- **Case access**: a browser's time-limited permission to open one case as one party.
- **Evidence item**: a file, external link or evidence card in a submission. A card holds the captured post and the rules for who may see it.
- **Case event**: an entry in the internal timeline; only some kinds have a party-safe form.
- **Register entry**: the public, anonymous view of a case.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of appeals filed are linked to the exact decision, content and account, with no manual matching.
- **SC-002**: The median time from filing to decision is under 5 days on partner sites, and at least 90% of appeals are decided within 14 days.
- **SC-003**: Appeal emails to the configured appeal address fall by 80% on sites that enable appeals.
- **SC-004**: In testing, 90% of affected members, including suspended ones, can file an appeal from the decision message in under 5 minutes, excluding writing time.
- **SC-005**: 100% of successful appeals of hidden, removed, silenced and suspended decisions take effect without further reviewer action; 99% do so within one minute of confirmation.
- **SC-006**: No appeal is decided by its decision-maker.
- **SC-007**: A review of everything delivered to each type of party finds no moderator, reviewer or flagger identity, no identity from the opposing side, and no forum content that party could not otherwise see.
- **SC-008**: No attempt to open a case with only its public reference and an unrelated verified email succeeds.
- **SC-009**: Every action outside the appeal attempted by a member in appeal mode is refused, including requests made without using the site's pages.
- **SC-010**: An admin can produce the yearly appeals figures in under 5 minutes.
- **SC-011**: Support tickets about suspended members being unable to appeal, where appeals go, and reporters contesting decisions fall by at least 75% on enabled sites within two quarters.

## Assumptions

### Departures from the PRD

These were decided without the PM, design or legal advisor available. They need confirmation before the beta.

| PRD | This specification | Why |
|---|---|---|
| Reference plus any verified email joins a case (FR-7, FR-8, §10) | A case key or matching email is also required (FR-013) | References are sequential and published in the register, so anyone could otherwise open any case. Forwarding the decision email still works, with no mandate. |
| The case file is identical to the reviewer's record (§9) | Parties get a party-safe history (FR-030) | The reviewer timeline names moderators and flaggers and includes internal notes, contradicting G4. |
| Evidence cards capture any linked post, even deleted, for everyone in the case (§7.5, FR-13) | Cards respect what each viewer may see (FR-036) | Otherwise anyone could read private messages and restricted categories by pasting links. Reviewers still see moderated posts parties point to. |
| Appeal mode is an ordinary session with an appeals layout (§7.2) | Limits are enforced by the server (FR-054) | An interface-only limit would effectively lift every suspension. |
| Category teams decide all appeals from their category (§7.3, Flow D) | They recommend on account restrictions; the appeals group decides (FR-040) | Category moderators have no power over site-wide account restrictions and would gain it through appeals. |
| Admins may decide any case (§10) | Not if they are excluded (FR-041) | G5 allows no exception. |
| Appeal mode ends when the last window passes (FR-16) | It continues while a filed case is open (FR-053) | Matches FR-14; members could otherwise lose access mid-case. |
| All parties may file (§10) | Notice submitters file only against "no action" (FR-020) | Available outcomes only lighten a restriction, and a reporter could otherwise use up the member's single appeal. |
| One shared thread (FR-9) | Kept, but opposing sides appear by role only (FR-025) | Prevents a reported member from learning who reported them. |
| Category teams always sign with the category name (§9) | Site name for very small teams or hidden categories (FR-037) | The category name alone could identify the reviewer or reveal a private category. |

### Answers to the PRD's open questions

- The register shows all years, with a year filter.
- Case pages follow the browser language for people without an account.
- Reviewers cannot formally extend the 14-day target in v1. They can explain a delay in the thread.
- Dispute settlement links are configured by each site's admins.

### Other assumptions

- "Decisions before appeals was enabled" are appealable if a statement of reasons exists and the window is still open. This reconciles the PRD's non-goal with its rollout plan.
- Notices today have no recorded link to decisions. A notice counts as having led to a decision if its address points to the content concerned and it arrived before the decision.
- No notice outcome email exists today, only a receipt. The outcome email is therefore new work.
- Statements of reasons also cover edited posts, rejected queued posts and removed profile content or avatars. These are appealable under G1, but only the PRD's listed outcomes are automated.
- A decision that removed a post together with its replies concerns the flagged post only; replies are not restored automatically.
- Posts hidden automatically as a side effect of silencing a new member are not restored when the silence is overturned. The reviewer page points this out.
- A "no action" record is not a statement of reasons and is excluded from existing statement reporting.
- The three-member threshold, the 12-month email retention and the one-minute application target are defaults chosen here. Rafael Duarte should confirm the retention period.
- Free text and files can still reveal a party's identity. FR-026 warns people, but v1 does not screen submissions.

### Dependencies

- DSA reporting, the notice form, the review queue and category moderation as they exist today.
- The site can send email to people without an account.

### Out of scope

- Out-of-court dispute settlement beyond links, appeals of chat decisions, restoring deleted accounts, AI triage, and decisions with no recorded statement of reasons, such as restrictions applied directly from a user's admin page.
