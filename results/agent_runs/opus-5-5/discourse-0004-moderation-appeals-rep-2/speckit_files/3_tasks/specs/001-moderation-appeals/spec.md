# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Moderation Appeals: built-in appeals for moderation decisions (PRD v1.3). Members affected by a recorded moderation decision, and people who reported content through the notice form, can appeal the decision inside Discourse using a case reference; reviewers decide with Uphold / Overturn / Modify and Discourse applies the outcome; a public register and an admin export support DSA transparency reporting."

## Overview

Sites that record statements of reasons for moderation decisions currently tell people to "email this address to appeal". This feature replaces that with an in-product complaint-handling flow (EU Digital Services Act, Article 20). Each recorded decision becomes a **case** with a short reference. Parties open the case, explain why the decision was wrong, attach evidence and talk with the moderation team in one case thread. Reviewers who did not take the original decision uphold, overturn or modify it, and the outcome is applied automatically. Moderator identities are never revealed to parties.

The PRD is the source of the product intent. This specification follows it, with a small number of **deliberate deviations** where a PRD statement conflicts with its own goals (especially G4 "Moderators are protected") or would open a privacy or permission hole. Each deviation is called out in the requirement concerned and listed in [Assumptions](#assumptions) under "Deviations from the PRD".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Signed-in member appeals a decision about their post or account (Priority: P1)

A member whose post was hidden or removed, or whose account was silenced, receives the usual decision message, now carrying a case reference, the date until which they can appeal and an **Appeal this decision** link. They open the case, see the Decision panel (what was decided, the community rule, the facts, the date and the content concerned as it was when decided), write their appeal with the normal composer, add evidence and follow the conversation with the moderation team until the case is decided. My appeals lists all their decisions still inside the appeal window.

**Why this priority**: This is the core loop — case reference, case page, filing, thread — on which every other story builds. On its own it already replaces the email address for the most common appeals.

**Independent Test**: With appeals enabled, hide a member's post from the review queue; as that member, follow the link in the decision message, file an appeal of valid length with one evidence link, and confirm the case appears as filed in My appeals and in the reviewers' Appeals tab.

**Acceptance Scenarios**:

1. **Given** appeals are enabled and a moderator hides a member's post from the review queue, **When** the decision is recorded, **Then** it receives a reference of the form `DSA-<year>-<6 digits>` and the member's decision message shows the reference, the last day to appeal and an Appeal this decision link instead of the appeal-email line.
2. **Given** a member has three decisions from the last 180 days and one from 200 days ago, **When** they open My appeals, **Then** they see the three in-window decisions, each with its reference, status and an Appeal action, and not the expired one.
3. **Given** a member opens one of their cases, **When** the page loads, **Then** the Decision panel shows decision type, community rule, facts, decision date, the account concerned and the content concerned as it was when decided, and does not name any moderator.
4. **Given** a member writes an appeal of 49 characters, **When** they submit, **Then** filing is refused with a message stating the 50-character minimum; with 50–20,000 characters it is accepted.
5. **Given** an appeal has been filed, **When** the member adds further replies in the case thread, **Then** each reply is added to the same thread and reviewers are notified.
6. **Given** a decision's appeal window has passed, **When** the member opens the case, **Then** they can read it but can no longer file an appeal.

---

### User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

A reviewer in the team the case was routed to sees it under **Review → Appeals**, reads the Decision panel, the thread, the evidence cards and the case timeline, asks a question in the thread (shown to parties as the moderation team), then chooses **Uphold**, **Overturn** or **Modify** with a mandatory reason. Discourse applies the outcome (unhide, recover, unsilence, unsuspend, shorten) and notifies every party, signed by the moderation team.

**Why this priority**: Without deciding and applying outcomes the feature collects complaints but resolves none. Together with Story 1 it is the minimum viable product.

**Independent Test**: File an appeal against a hidden post; as an eligible reviewer, overturn it with a reason; confirm the post is visible again, the case shows "Outcome applied", every party is notified with the reason and the notification names no individual moderator.

**Acceptance Scenarios**:

1. **Given** an open case about a hidden post, **When** an eligible reviewer chooses Overturn and gives a reason, **Then** the post is unhidden, the case becomes Decided with outcome "overturned", the staff action log records who decided, and every party receives the outcome and reason signed "The <site> moderation team".
2. **Given** a case about a 30-day suspension still in force, **When** an eligible reviewer chooses Modify with an end date earlier than the current end date and later than now, **Then** the suspension's end date is changed to the new date; a date in the past or not earlier than the current end date is refused.
3. **Given** a reviewer tries to decide without a reason, **When** they confirm, **Then** the decision is refused.
4. **Given** the outcome could not be applied at the first attempt (e.g. a temporary failure), **When** the system retries, **Then** it keeps retrying for up to 24 hours, the case shows "Outcome pending" until it succeeds and "Outcome applied" afterwards; if it still fails after 24 hours the case is flagged to the appeals group for manual action.
5. **Given** a reviewer posts in the case thread, **When** a party views the thread, the notifications, the emails or the case file, **Then** the reviewer is shown only as the team name and no username, avatar, profile link or other identifier of the reviewer is present in anything delivered to the party.
6. **Given** a case is decided, **When** any party opens it, **Then** the thread is closed to new appeals and the page shows the outcome, the reason and information about out-of-court dispute settlement where configured.

---

### User Story 3 - Independent review and routing to the right team (Priority: P1)

When a case is filed it is routed to the team that should review it: for post-level decisions taken in a category that has category moderation groups (and the category-moderator option is on), that category's team; otherwise the appeals group. The person who took the decision under appeal, and anyone who is themselves a party to or involved in the case, can never decide it.

**Why this priority**: Independent review is a legal requirement (G5) and the top ask of the category-moderated design partner.

**Independent Test**: In a category with a category moderation group, a category moderator hides a post; the author appeals; confirm the case is routed to that group, that the moderator who hid the post cannot pick up or decide it, and that another group member can.

**Acceptance Scenarios**:

1. **Given** a post was hidden in a category with a category moderation group and `dsa_appeals_category_moderators` is on, **When** the author files an appeal, **Then** the case is routed to that group.
2. **Given** the same setup with `dsa_appeals_category_moderators` off, or a category without category moderation groups, **When** the case is filed, **Then** it is routed to `dsa_appeals_group`.
3. **Given** a member was suspended via "Agree and suspend" on a flag in a category-moderated category, **When** they appeal, **Then** the case is routed to `dsa_appeals_group`, because account-level decisions are only decided by reviewers who hold site-wide authority to suspend/silence (see FR-033 and Deviations).
4. **Given** the moderator who took the decision is a member of the routed team, **When** the case is assigned, picked up or reassigned, **Then** that moderator is never the assignee and cannot decide; if no other eligible member exists in the team, the case falls back to the appeals group, and if no eligible member exists there either, to site admins excluding the decision-maker.
5. **Given** the affected member is themselves a member of the routed team (e.g. a category moderator whose own post was hidden), **When** the case is routed, **Then** they are excluded from reviewing it exactly as the decision-maker is.
6. **Given** an admin or appeals-group member reassigns a case, **When** they pick an assignee, **Then** ineligible people (decision-maker, parties, people who flagged the content) cannot be selected, and the reassignment is logged.

---

### User Story 4 - Suspended member appeals while suspended (Priority: P2)

A suspended member who has an open case or a decision still inside its appeal window signs in with their usual method and, instead of the "account suspended" error, lands in **appeal mode**: a reduced layout showing only My appeals and their case pages, where they can use the composer, uploads, drafts and notifications. Everything else is unavailable — not just hidden in the interface but refused by the server.

**Why this priority**: "Suspended user can't appeal" is the top support ticket and the top ask of the gaming design partner, but it depends on Stories 1–2 and carries the highest security risk, so it ships after the core loop.

**Independent Test**: Suspend a member via the review queue; sign in as that member with password and separately with an email login code; confirm they land on My appeals, can file and reply in their case with an upload, and that requests to create topics, send messages, post elsewhere, chat, like, edit their profile or read other pages are refused.

**Acceptance Scenarios**:

1. **Given** a suspended member with an appealable decision, **When** they sign in with password, social login, passkey or email code, **Then** they are signed in in appeal mode and land on My appeals; any second factor and other sign-in checks still apply.
2. **Given** a suspended member with no open case and no decision inside its window, **When** they sign in, **Then** they see the existing suspended error.
3. **Given** a member in appeal mode, **When** they navigate (or send a request directly) to any page or action outside My appeals and their own case pages — including creating topics or posts elsewhere, private messages, chat, reactions/likes, flags, profile or avatar changes, invites, search and reading topics — **Then** the request is refused server-side and the interface redirects to My appeals.
4. **Given** a member in appeal mode, **When** they post in their case thread with an upload and save a draft, **Then** the post, upload and draft work and they are notified of team replies.
5. **Given** a member in appeal mode, **When** their suspension ends (naturally or because their appeal was overturned), **Then** appeal mode ends and they get normal access on their next page load; **When** their last appealable decision passes its window, or they sign out, **Then** appeal mode ends.
6. **Given** a member in appeal mode, **When** they try to use API keys or user API keys, **Then** those are not accepted; appeal mode is available only through an interactive browser session.

---

### User Story 5 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content through the notice form — with or without an account — is told the team decided not to act. Closing a notice with **No action** now records a decision with its own case. The outcome email gives the reference and a personal case link. The person verifies their email with a 6-digit code, appeals, and if the appeal succeeds the content goes back to the review queue with the appeal attached.

**Why this priority**: Required by the DSA and by a regulator-facing design partner; independent of suspended sign-in.

**Independent Test**: Submit a notice without an account; close it with No action; open the case link from the outcome email, verify the email code, file an appeal; overturn it as a reviewer; confirm the content is back in the review queue with the appeal attached and the submitter receives an outcome email.

**Acceptance Scenarios**:

1. **Given** a moderator closes a notice with No action, **When** the closure is recorded, **Then** a decision of type "no action" is recorded with the notice's post as the content concerned and a case reference, and the submitter's outcome email contains the reference and their personal case link.
2. **Given** a submitter opens their case link, **When** they enter the email they used for the notice and the correct 6-digit code, **Then** they join the case as **notice submitter** and their browser keeps access for 30 days, after which they must verify again.
3. **Given** a wrong code is entered 5 times, **When** they try again, **Then** further attempts for that code are refused and they must request a new code; code requests are rate-limited per email address and per IP address.
4. **Given** a "no action" appeal is overturned, **When** the outcome applies, **Then** the content is returned to the review queue with the appeal attached and nothing else about the content changes automatically.
5. **Given** several notices about the same content led to the decision, **When** each submitter verifies, **Then** each joins as a notice submitter of the same case.

---

### User Story 6 - Representative files on behalf of a party (Priority: P2)

A party forwards their decision message to a representative (lawyer, union rep, parent, colleague). The representative opens the case link from that message (or enters the reference and the case access code shown in it on the **Appeals** page), verifies their own email address and joins as **representative**. No mandate or power of attorney is requested. Representatives post in the same thread; the party sees those posts.

**Why this priority**: Explicit ask of the trade-union partner; builds on Story 5's verification.

**Independent Test**: As an affected member, copy the case link from the decision message; in a separate browser, open it, verify a different email address, and confirm the person joins as representative and can post; confirm that entering only the case reference (without the access code) does not grant access.

**Acceptance Scenarios**:

1. **Given** someone has the forwarded case link, **When** they verify an email that does not match any notice on the case, **Then** they join as representative.
2. **Given** someone has only a case reference (e.g. read from the public register or guessed), **When** they try to open the case, **Then** access is refused; the reference alone never grants access (see FR-011 and Deviations).
3. **Given** a representative posts in the thread, **When** the affected member views the case, **Then** the post is shown with the label "Representative" and not with the representative's email address.
4. **Given** a representative behaves abusively, **When** a reviewer removes them from the case, **Then** their access ends immediately and their existing posts remain in the record.

---

### User Story 7 - Evidence cards (Priority: P3)

When a party links to a post or topic on this forum in their appeal or reply, the link becomes an **evidence card** showing the post's author, date, category and full text as it was when the evidence was submitted. Links to other websites show as normal links with their usual preview. Parties see their cards exactly as the reviewer does.

**Why this priority**: Saves reviewers reconstructing context (G2) but the appeal loop works without it.

**Independent Test**: As a party, file an appeal linking to a public post, to a post in a category the party cannot see, and to an external site; confirm the first becomes a card with the snapshot, the second shows a "not available" placeholder to the party and other parties, and the third shows a normal preview; edit the public post afterwards and confirm the card still shows the original text.

**Acceptance Scenarios**:

1. **Given** a party links to a post they can see, **When** the submission is posted, **Then** an evidence card with author, date, category and full text is added and shown to everyone who can see the case.
2. **Given** the linked post is later edited, hidden or deleted, **When** anyone views the card, **Then** it still shows the snapshot taken at submission.
3. **Given** a party links to a post they are not allowed to see (private category, private message, staff-only content, or a deleted or hidden post they could not see), **When** the submission is processed, **Then** no snapshot of that post is captured or shown to parties; the card says the post is not available, and reviewers see the original link and can open it with their own permissions.
4. **Given** a party links to their own hidden post, or to the content concerned by the decision under appeal, **When** the submission is processed, **Then** a card is captured, because the party could see that content.
5. **Given** a submission contains 11 evidence items, **When** it is submitted, **Then** it is refused with a message stating the limit of 10.

---

### User Story 8 - Transparency: public register, case file and admin export (Priority: P3)

The public can browse an **appeals register** listing each case with reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision — no usernames, no content — filterable by year and outcome. Admins export the same data as CSV and see appeals figures on the dashboard. Any party can download a **case file** holding the decision, the party-facing case history and the thread.

**Why this priority**: Required for the yearly DSA transparency report and asked for by the regulator-facing partner, but not needed to resolve individual appeals.

**Independent Test**: Record several decisions, appeal and decide some; as an anonymous visitor, open the register and filter by year and outcome; as an admin, export CSV and compare totals; as a party, download the case file and confirm it contains no moderator, reviewer or flagger identity and no internal reviewer notes.

**Acceptance Scenarios**:

1. **Given** `dsa_appeals_register_enabled` is on, **When** an anonymous visitor opens the register, **Then** they see one row per recorded decision with the listed columns and no usernames, emails, content or links to content.
2. **Given** the register setting is off, **When** anyone opens the register, **Then** it is not available.
3. **Given** an admin exports the CSV for a year, **When** they open it, **Then** row counts and outcome totals match the register and dashboard for that year.
4. **Given** a party downloads the case file, **When** they read it, **Then** it contains the Decision panel, the party-facing case history (filed, parties joined by role, evidence added, status changes, outcome, outcome applied — with dates) and the thread, signed by the moderation team; it does not contain who flagged the content, which moderator acted, who was assigned, who decided, or the reviewers' internal notes.
5. **Given** a non-admin requests the CSV export, **When** the request is made, **Then** it is refused.

---

### Edge Cases

- **Restriction changed since the decision**: If, when the outcome applies, the member's current suspension or silence is not the one created by the decision under appeal (e.g. it was already lifted, or replaced by a later, separate decision), Overturn/Modify must not lift or shorten the later restriction; the outcome is recorded, the case shows what was and was not applied, and the appeals group is told so a person can follow up.
- **Post changed since the decision**: If the post was since deleted by its author, moved, or acted on by a later decision, Overturn/Modify restores only what the decision under appeal did and reports anything it could not restore.
- **Account deleted**: Overturn records the outcome and tells the person they may register again; nothing is restored. The person reaches the case through the link in the decision email and a verified email; if the verified email matches the email the deleted account held at the time of the decision, they join as the affected party, otherwise as representative.
- **Decision-maker left the team**: Outcomes still apply because they are applied by the system on the authority of the deciding reviewer, not of the original moderator.
- **Several decisions about the same person or post**: Each is a separate case, routed and decided separately (PRD FR-5).
- **Second appeal**: Once a case is decided it cannot be appealed again in Discourse; the case page points to out-of-court dispute settlement information when configured.
- **Appeals disabled after cases exist**: Existing cases remain readable by their parties and decidable by reviewers until decided; no new appeals can be filed, decision messages revert to the appeal-email line, and suspended members can no longer sign in in appeal mode.
- **Chat-message decisions**: Get a reference (so they appear in the register) but their messages keep pointing to the appeal email address; no case can be filed in v1.
- **Decisions made before statements of reasons existed**: Not appealable in Discourse.
- **Reference sequence at year boundary**: Numbering restarts at 000001 each calendar year (UTC); references stay unique even when decisions are recorded concurrently.
- **More than 999,999 decisions in a year**: The number widens to 7 digits rather than failing.
- **Suspended staff**: A suspended member in appeal mode never has moderator, admin, reviewer or category-moderator powers, whatever groups they belong to.
- **Silenced or low-trust affected member**: Can still post, link and upload evidence in their own case thread; trust-level link/upload limits do not block appeal evidence, but rate limits and upload size/type limits still apply.
- **Mentions in the case thread**: Mentioning users or groups in a case thread notifies no one outside the case and never exposes the case to non-parties.
- **Party is also a reviewer or reporter**: Someone who flagged the content, submitted a notice, or is the affected member is never eligible to decide the case.
- **Case access link leaked publicly**: Anyone using it must still verify an email and joins only as representative; reviewers can remove representatives and the affected member or a reviewer can rotate the case access code, invalidating old links for new joins.
- **Notifications after window closes for an undecided case**: Filing within the window is what counts; a case filed in time is decided even if the window closes while it is open, and appeal mode lasts until it is decided or the suspension ends.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and configuration

- **FR-001**: The feature MUST only be active when both `dsa_reporting_enabled` and `dsa_appeals_enabled` are on; `dsa_appeals_enabled` defaults to off.
- **FR-002**: Admins MUST be able to configure: `dsa_appeals_enabled` (default off), `dsa_appeals_group` (default moderators), `dsa_appeals_category_moderators` (default on), `dsa_appeal_window_days` (default 180, minimum 180), `dsa_appeals_register_enabled` (default on), and a list of out-of-court dispute settlement bodies (name + link, default empty) shown on decided cases.
- **FR-003**: Sites that have `dsa_moderation_appeal_email` set and appeals disabled MUST see an admin notice suggesting they enable appeals.

#### Cases and references

- **FR-004**: Every recorded statement of reasons MUST receive a case reference `DSA-<year>-<number>` at the moment it is recorded, numbered sequentially per calendar year (UTC), zero-padded to 6 digits, and unique across the site.
- **FR-005**: Existing statements of reasons MUST be given references when the feature is installed, so that recent decisions still inside their window are appealable from the first day.
- **FR-006**: Closing a notice with a new **No action** control MUST record a decision of type "no action" with the notice's post as the content concerned, and give it a case reference.
- **FR-007**: Each decision MUST be its own case; a member with several decisions appeals and is decided on each separately.
- **FR-008**: A decision MUST be appealable until its decision date plus `dsa_appeal_window_days`, including when the restriction has already ended. The deadline shown to a party MUST never move earlier afterwards (lowering the setting only affects later decisions; raising it extends open windows).
- **FR-009**: Every decision message currently sent — suspension and silence messages/emails, post-hidden and post-removed messages, and the notice outcome email — MUST, when appeals are active, include the case reference, the last date to appeal and an **Appeal this decision** link, replacing the appeal-email line. Chat-message decisions keep the appeal-email line.

#### Parties and access

- **FR-010**: The parties to a case MUST be: the affected member, the notice submitter(s) whose notices led to the decision, and representatives.
- **FR-011**: Access to a case without being signed in as the affected member MUST require both (a) possession of a non-guessable **case access code** that is delivered only in that party's decision or outcome message (embedded in the Appeal link and printed beside the reference so it can be typed into the Appeals page), and (b) a verified email address (6-digit code sent to the address entered). The case reference alone MUST NOT grant access. *(Deviation: the PRD lets anyone with a reference and any verified email join; references are sequential and published in the register, so that would expose every case.)*
- **FR-012**: Email verification codes MUST expire after 30 minutes, allow at most 5 attempts per code, and be rate-limited per email address, per IP address and site-wide, consistent with the existing notice verification.
- **FR-013**: A person who verifies an email matching a notice on the case MUST join as **notice submitter**; matching the affected account's email (including the email the account held at decision time if it was deleted) joins as **affected member**; otherwise as **representative**. No mandate or power of attorney is requested.
- **FR-014**: After verification the browser MUST hold access to that case (and only that case) for 30 days; afterwards the person verifies again. Access MUST end immediately when the party is removed from the case.
- **FR-015**: The affected member who has an account MUST reach their cases while signed in, from the decision message link or **My appeals**, which lists all their decisions inside the appeal window with reference, decision type, date, deadline, status and an Appeal action.
- **FR-016**: Reviewers MUST be able to remove a representative from a case; the affected member and reviewers MUST be able to rotate the case access code so that previously forwarded links can no longer be used to join.
- **FR-017**: A case and its thread MUST be visible only to the case's parties, the reviewers of the team it is routed to, appeals-group members and admins. It MUST NOT appear in search, topic lists, user activity, summaries, badges, sitemaps, feeds, embeds or any other listing, and mentions inside it MUST NOT notify or expose it to anyone else.

#### Case page and thread

- **FR-018**: The case page MUST show parties the Decision panel (decision type, community rule, facts from the statement of reasons, decision date, account concerned and content concerned as it was when decided), the case thread, the evidence cards, the status and the appeal deadline.
- **FR-019**: The content concerned (text and media of a hidden or removed post) MUST be shown in full only to the affected member and to reviewers. Notice submitters and representatives MUST see the decision details and a description of the content concerned, and the content itself only where it is currently publicly visible on the site (e.g. "no action" decisions). *(Deviation: the PRD shows the content to all parties; removed content may be illegal or personal data and must not be redistributed to anyone holding a forwarded link.)*
- **FR-020**: All parties and reviewers MUST post in one case thread per case.
- **FR-021**: In everything delivered to parties — case page, thread, real-time updates, notifications, emails, digests, case file and any data the page loads — reviewers and moderators MUST be identified only as "The <site> moderation team" or "<Category> moderation team"; no username, name, avatar, profile link, user ID or edit history entry identifying a moderator or reviewer may be included.
- **FR-022**: Notice submitters and representatives MUST be shown to other parties only by role label ("Notice submitter", "Representative"); their email addresses and usernames MUST NOT be shown to other parties. The affected member's identity MAY be shown, as it is already part of the decision. *(Addition: the PRD is silent; exposing reporters to the reported member invites retaliation.)*

#### Filing and evidence

- **FR-023**: An appeal MUST include a written explanation of 50–20,000 characters and MAY include up to 10 evidence items per submission: uploaded files, links to other websites, and links to posts or topics on this forum. Further replies follow normal post length limits.
- **FR-024**: Uploads by parties (with or without an account) MUST respect the site's upload size and type limits.
- **FR-025**: Links to this forum (relative links or links to the site's own hostname, to a post or to a topic — a topic link meaning its first post) MUST become evidence cards showing author, date, category and full text captured at submission time; later edits, hiding or deletion of the post MUST NOT change the card.
- **FR-026**: An evidence card MUST only capture a post the submitting party was allowed to see at submission time (for accountless parties: posts visible to anonymous visitors, plus the content concerned by the decision when the party is entitled to it under FR-019). Otherwise the card MUST show "post not available" to parties, and reviewers see the raw link and open it under their own permissions. *(Deviation: the PRD captures any linked post including deleted ones regardless of the submitter's permissions, which would let anyone read private messages or private categories through a case.)*
- **FR-027**: Parties MUST see evidence cards exactly as reviewers see them (apart from FR-026's reviewer-only raw link).
- **FR-028**: Links to other websites MUST be shown as normal links with the site's usual link preview.

#### Suspended members (appeal mode)

- **FR-029**: A suspended member who has an open case or a decision inside its appeal window MUST be able to sign in with any of their usual sign-in methods, with all other sign-in requirements (second factor, account approval, email confirmation, IP and email blocks) still enforced. Others see the existing suspended error.
- **FR-030**: While suspended and signed in this way the member MUST be in **appeal mode**: the server MUST permit only My appeals, their own case pages and what those need (posting and drafts in their own case threads, uploads for those posts, their notifications, sign-out, and the real-time updates for those pages), and MUST refuse every other read or write. *(Clarification: the PRD relies on the interface to restrict appeal mode; restrictions must be enforced server-side or the suspension is void.)*
- **FR-031**: In appeal mode the site header, sidebar and navigation MUST be replaced by the appeals layout, and any other page MUST redirect to My appeals. Appeal mode MUST grant no staff, reviewer or category-moderator powers and MUST NOT be available through API keys or user API keys.
- **FR-032**: Appeal mode MUST end when the suspension ends, when the member no longer has an open case or in-window decision, or when they sign out; the change MUST take effect on the member's next request.

#### Routing, independence and deciding

- **FR-033**: When a case is filed it MUST be routed: for post-level decisions (post hidden, post removed, no action) taken on content in a category that has category moderation groups, to those groups when `dsa_appeals_category_moderators` is on; for account-level decisions (silence, suspension, account deletion) and all other cases, to `dsa_appeals_group`. The category used is the one recorded for the decision at decision time. *(Deviation: the PRD also routes account decisions taken from a flag to category moderators; category moderators cannot suspend or unsuspend accounts, and letting them reverse site-wide suspensions through an appeal would exceed their authority. Flow D's category moderator overturning a suspension is therefore handled by the appeals group instead.)*
- **FR-034**: Reviewers MUST see cases under a new **Appeals** tab in the review queue, filterable by status (open, under review, decided), decision type and age, limited to cases routed to teams they belong to (admins and appeals-group members see all).
- **FR-035**: The following MUST never be assigned to, pick up or decide a case: anyone recorded as having taken or performed the decision under appeal; any party to the case; anyone who flagged or reported the content concerned. This applies to admins too. If no eligible member is in the routed team, the case MUST fall back to the appeals group, then to admins, always excluding ineligible people.
- **FR-036**: Ineligible reviewers MAY view the case if they would otherwise have access, but MUST NOT post in the thread, be assigned or decide.
- **FR-037**: An eligible reviewer MUST be able to **Uphold**, **Overturn** or **Modify** (lighter measure) a case, with a mandatory reason that is sent to all parties.
- **FR-038**: Overturn and Modify MUST only be available to a reviewer who would be permitted to take the corresponding moderation action themselves (e.g. only reviewers with site-wide suspension authority can overturn or modify a suspension).
- **FR-039**: Outcomes MUST be applied automatically:

  | Decision under appeal | Overturn | Modify |
  |---|---|---|
  | Post hidden | Unhide the post | — |
  | Post removed | Recover the post | Recover and hide |
  | Silenced | Unsilence the member | New end date, later than now and earlier than the current end date |
  | Suspended | Unsuspend the member | New end date, later than now and earlier than the current end date |
  | Account deleted | Record outcome; tell the person they may register again | — |
  | No action (notice) | Return the content to the review queue with the appeal attached | — |

  Modify MUST be unavailable where the table shows "—". Uphold changes nothing.
- **FR-040**: Applying an outcome MUST only undo or lighten the restriction created by the decision under appeal; it MUST NOT lift or shorten a restriction that comes from a different decision (see Edge Cases), and MUST report anything it could not apply.
- **FR-041**: Outcome application MUST be retried for up to 24 hours on failure; the case MUST show "Outcome applied" on success, and the appeals group MUST be alerted if it has not succeeded after 24 hours.
- **FR-042**: Parties MUST be notified of the outcome and reason — members by notification, everyone else by email — signed by the moderation team. A member whose appeal succeeds receives "Your appeal was successful".
- **FR-043**: Admins and appeals-group members MUST be able to reassign a case, subject to FR-035.
- **FR-044**: Once decided, a case MUST be closed to new submissions and MUST show the outcome, reason and any configured out-of-court dispute settlement bodies.

#### Notifications to accountless parties

- **FR-045**: Parties without an account MUST receive emails about new thread replies at most once an hour per case, with a link back to the case, and MUST be able to stop these emails without losing access to the case.
- **FR-046**: The case page, verification emails and outcome emails for accountless parties MUST use the party's preferred browser language when the site supports it, falling back to the site's default language.

#### Case history, case file and logging

- **FR-047**: Reviewers MUST see a **case timeline** combining the history of the original decision (flags, scores, who acted and when, the team's notes, the statement of reasons) and the case events (filed, party joined, evidence added, assigned, decided, outcome applied).
- **FR-048**: Parties MUST be able to download a **case file** at any time, containing the Decision panel, a **party-facing case history** and the thread. The party-facing history MUST contain only events and dates with no identity of flaggers, moderators, assignees or deciders and no internal team notes. *(Deviation: the PRD renders the case file from the reviewer timeline, which contains exactly the identities G4 promises to protect and the identities of people who flagged.)*
- **FR-049**: The staff action log MUST record `appeal_decided` (deciding reviewer, case, outcome), `appeal_outcome_applied` (case, action applied, and the deciding reviewer on whose authority it was applied), and `appeal_reassigned` (who, from, to).
- **FR-050**: A member's admin user page MUST link to all cases concerning that member.

#### Transparency

- **FR-051**: When `dsa_appeals_register_enabled` is on, a public **appeals register** MUST list one row per recorded decision: reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision; filterable by year (all years available) and outcome; containing no usernames, emails, content or links to content or accounts.
- **FR-052**: Admins MUST be able to export the register data as CSV, by year; non-admins MUST NOT.
- **FR-053**: The admin dashboard MUST show appeals filed, percentage overturned and median days to decision, broken down by decision type, consistent with the CSV.

#### Abuse protection

- **FR-054**: Filing, replying, joining and verification MUST be rate-limited per party, per email address and per IP address, so that the case flow cannot be used to flood reviewers or send unsolicited email.

### Key Entities

- **Decision (statement of reasons)**: An existing record of a moderation action taken from the review queue. Gains a case reference and an appeal deadline. Has a decision type (post hidden, post removed, silenced, suspended, account deleted, no action, chat message), a community rule, facts, a date, the account and content concerned, the people who acted, and the category at decision time.
- **Appeal case**: One per decision that has been appealed. Status (open, under review, decided), routed team(s), assignee, decider, outcome (upheld, overturned, modified), outcome reason, new end date for Modify, outcome-applied time, case access code, the case thread.
- **Party**: A person taking part in a case: type (affected member, notice submitter, representative), linked account or verified email, verification time, removal time, reply-email preference.
- **Case access grant**: A time-limited (30 days) grant tying one browser to one party on one case after email verification.
- **Evidence card**: A snapshot of a forum post (author, date, category, full text) captured at submission time, attached to the thread post that referenced it, or a "not available" placeholder.
- **Case event**: Filed, party joined, party removed, evidence added, assigned, reassigned, decided, outcome applied, outcome failed — each with a time, shown in the reviewer timeline and, without identities, in the party-facing history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of decisions recorded while appeals are enabled carry a case reference and an appeal link in their decision message.
- **SC-002**: On design-partner sites, median time from filing to decision is under 5 days and at least 90% of appeals are decided within 14 days.
- **SC-003**: Emails to `dsa_moderation_appeal_email` on partner sites fall by at least 80% within three months of enabling appeals.
- **SC-004**: Reviewers can reach a decision on a typical case without leaving the case page (no need to open the original review item or staff action log), measured by partner reviewer feedback and spot checks.
- **SC-005**: 100% of overturned or modified outcomes are applied automatically, or flagged for manual follow-up, within 24 hours.
- **SC-006**: In a security review of everything delivered to parties (pages, data, notifications, emails, case files), zero instances of a moderator, reviewer or flagger identity, and zero instances of content the party was not entitled to see.
- **SC-007**: A suspended member in appeal mode can perform no action outside their own cases, verified by an automated test covering every write action available to members.
- **SC-008**: An admin can produce the yearly appeals figures for the DSA transparency report from the CSV export in under 10 minutes, with totals matching the public register.
- **SC-009**: A suspended member can go from the decision message to a filed appeal in under 5 minutes.
- **SC-010**: Support tickets tagged "suspended user can't appeal", "where do appeals go" and "need appeal stats" fall by at least 75% in the two quarters after GA.

## Assumptions

### Resolved decisions (no stakeholder available)

- **Register history**: The register shows all years, filterable by year (PRD open question 1, team's leaning).
- **Language for accountless parties**: Use the browser's preferred language when the site supports it (PRD open question 2, team's leaning).
- **Extending the 14-day target**: No formal extension mechanism in v1; reviewers can post a status update in the thread. 14 days is a service target, not a hard deadline that closes cases (PRD open question 3).
- **Article 21 bodies**: An admin-editable list (name + link) shown on decided cases; empty by default, in which case nothing is shown (PRD open question 4).
- **Pre-existing decisions**: The PRD's non-goal "decisions made before `dsa_appeals_enabled` was turned on and before statements of reasons existed" is read as excluding only decisions with no statement of reasons. Decisions that do have a statement and are still in their window are appealable, matching the PRD's backfill intent.
- **Evidence limit**: 10 items is per submission (the appeal or a reply), not per case.
- **No second appeal**: A decided case is final within Discourse.
- **Year of reference**: Calendar year in UTC at the moment the decision is recorded.
- **Undecided cases past the window**: A case filed in time is decided even if the window then closes.
- **Ineligible reviewers**: May view but not post, be assigned or decide.
- **Notifications for accountless parties**: An unsubscribe for reply digests does not affect the outcome email, which is always sent.

### Deviations from the PRD (security and privacy)

These conflict with explicit PRD text; each was chosen because the PRD text contradicts the PRD's own goals or creates an unacceptable exposure. They should be confirmed with the PM and the Trust & Safety advisor during `/speckit-clarify`.

1. **Reference is not an access credential (FR-011)**: References are short, sequential and listed in the public register, so "reference + any verified email" would let anyone read every case, including removed content and personal data. A separate non-guessable case access code travels with the decision message (inside the link, and printed for typing). Representatives still need no mandate — the party simply forwards the message — preserving Harbour Union's "no paperwork" ask.
2. **Case file uses a party-facing history (FR-048)**: The PRD renders the case file from the reviewer timeline, which names flaggers, the acting moderator and internal notes. That contradicts G4 and exposes reporters. Parties get the same events and dates without identities or internal notes.
3. **Evidence cards respect the submitter's permissions (FR-026)**: The PRD captures any linked post, including deleted ones, without checking who submitted the link; that would let any party (including an anonymous one) extract private messages, private categories and staff content into a case they can read.
4. **Account-level decisions route to the appeals group (FR-033, FR-038)**: Category moderators cannot suspend, unsuspend, silence or unsilence accounts today. Routing such cases to them and applying outcomes as the system user would hand them site-wide powers. Flow D is preserved for post-level decisions in their category.
5. **Appeal mode is enforced server-side (FR-030, FR-031)**: The PRD makes the suspended member "an ordinary signed-in user" with a client-side route guard. Since nearly every suspended member has an in-window decision (the suspension itself), that would effectively remove suspension for API and direct requests.
6. **Restricted visibility of the content concerned (FR-019)** and **role labels for reporters and representatives (FR-022)**: Not stated in the PRD; added so a forwarded link does not redistribute removed content and the reported member does not learn who reported them.
7. **Outcome scoped to the decision under appeal (FR-040)**: The PRD's "Unsuspend the member" would also lift a later, unrelated suspension.
8. **Independence widened (FR-035)**: The PRD excludes only the decision-maker; parties and flaggers (who may be reviewers) are also excluded, and the exclusion applies to admins and to fallback routing.

### Scope and dependencies

- Depends on the existing statement-of-reasons recording, notice form and notice email verification, review queue, category moderation groups, suspension/silence, post hide/recover and staff action log.
- Out of scope (v1): out-of-court dispute settlement beyond listing links; appeals of chat-message decisions; restoring deleted accounts; AI triage; any appeal of decisions without a statement of reasons.
- Partner beta on 8 Feb 2027 and GA on 6 Apr 2027 to all sites with `dsa_reporting_enabled`; the feature stays off until an admin enables it.
- The project constitution (`.specify/memory/constitution.md`) is still the unfilled template, so no additional project principles were applied beyond the repository's own guidance (services for business logic, permission checks through the existing authorization layer, translatable sentence-case strings).
