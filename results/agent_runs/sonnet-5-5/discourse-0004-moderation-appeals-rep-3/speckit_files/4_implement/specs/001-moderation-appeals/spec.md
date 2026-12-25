# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals` (no branch was created; no git hook is registered)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD v1.3 — Moderation Appeals: built-in appeals for moderation decisions (EU DSA Article 20 complaint handling), covering case references, party access, evidence, suspended-member appeal mode, reviewer routing and decisions, automatic outcome application, and transparency (public register + CSV export). Ships in core behind `dsa_appeals_enabled` (off by default; requires `dsa_reporting_enabled`)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Suspended member appeals their suspension (Priority: P1)

A member suspended after a moderator action receives a message with a short case reference and an "Appeal this decision" link. They sign in with their usual method and, instead of being turned away, land on **My appeals**. They open the case, see what was decided, the community rule, the facts and the post as it was when the decision was taken, write their appeal with formatting and uploads, attach evidence links, and follow replies from the moderation team until the case is decided.

**Why this priority**: This is the core gap today: suspended members cannot explain themselves, and appeals arrive as anonymous emails that take ~6 minutes each to reconstruct. Without this flow the feature has no value.

**Independent Test**: Suspend a test member through the review queue with appeals enabled, sign in as that member, open the case from My appeals, file an appeal with two evidence items, and confirm that the member can only reach appeal pages and that the case appears to reviewers with full context.

**Acceptance Scenarios**:

1. **Given** a member was suspended from the review queue and appeals are enabled, **When** they receive the suspension message, **Then** it contains the case reference, the last date to appeal and an "Appeal this decision" link, and no appeal-email line.
2. **Given** a suspended member whose decision is within its appeal window, **When** they sign in by password, social login, passkey or email code, **Then** they are signed in (not shown the "account suspended" error) and land on My appeals.
3. **Given** a member in appeal mode, **When** they open My appeals, **Then** every decision about them from the appeal window is listed with its case reference and an Appeal button.
4. **Given** an open case page, **When** the member views the Decision panel, **Then** it shows the decision type, community rule, facts from the statement of reasons, date, and the content concerned as it was when the decision was taken.
5. **Given** a member in appeal mode, **When** they request any page or data outside appeals (for example a topic list, another member's profile, search), **Then** the page redirects to My appeals, and the underlying data is also refused if requested directly.
6. **Given** a suspended member whose suspension has ended, whose last appealable decision window has closed, or who signs out, **When** they next sign in or load a page, **Then** appeal mode no longer applies (the normal sign-in rules apply).
7. **Given** a reviewer overturns the suspension, **When** the outcome is applied, **Then** the suspension ends immediately and the member gets a "Your appeal was successful" notification; if upheld, the member remains in appeal mode until the suspension ends or the window closes.
8. **Given** an appeal text shorter than 50 or longer than 20,000 characters, or more than 10 evidence items, **When** the member submits, **Then** submission is refused with a clear message and nothing is lost.

---

### User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

A reviewer (a member of the routed team) opens an appeal from **Review → Appeals**, sees the decision, the case thread, the evidence cards and the full case timeline, optionally asks the parties a question, and chooses **Uphold**, **Overturn** or **Modify** with a written reason. The system applies the outcome (unhide, recover, unsilence, unsuspend, shorten, or return to the review queue) and notifies everyone, signed by the moderation team.

**Why this priority**: Together with Story 1 this completes the minimum complaint-handling loop; automatic application is what stops reviewers hunting for user pages and posts.

**Independent Test**: File an appeal for each decision type, decide each with Overturn and (where available) Modify as a reviewer who did not take the original decision, and verify the resulting state and notifications.

**Acceptance Scenarios**:

1. **Given** an appeal about a decision taken in a category that has category moderators and category routing is on, **When** the case is filed, **Then** it is routed to those category moderator groups; otherwise it is routed to the configured appeals group.
2. **Given** the reviewer who took the decision is on the receiving team, **When** the case is assigned or picked up, **Then** that person cannot take or decide it; it goes to another team member, or to the appeals group if no other team member exists. This holds for administrators too.
3. **Given** the reviewer chooses any outcome, **When** they confirm without a reason, **Then** it is refused; with a reason, the reason is sent to all parties.
4. **Given** each decision type under appeal, **When** the reviewer chooses Overturn or Modify, **Then** the outcome matches the outcome table in FR-028.
5. **Given** the outcome could not be applied (temporary failure), **When** the system retries, **Then** the case shows the outcome as pending, retries for up to 24 hours, and shows "Outcome applied" on success; if it never succeeds administrators are alerted.
6. **Given** a reviewer posts in the case thread, **When** a party views it, **Then** it appears under the team name ("<Site> moderation team" or "<Category> moderation team"), never the reviewer's name.
7. **Given** the reviewer filters the Appeals tab by status, decision type and age, **When** filters change, **Then** only matching cases are listed.

---

### User Story 3 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content through the notice form (with or without an account) receives an outcome email with the case reference and an "Open your case" link. They verify their email with a 6-digit code, see the decision and thread, file their appeal with evidence, and stay verified in that browser for 30 days.

**Why this priority**: Closes a regulator-raised gap ("reporters cannot contest a no-action outcome") but depends on the case, thread and review machinery from Stories 1–2.

**Independent Test**: Submit a notice, have a reviewer close it with "No action", open the emailed link in a fresh browser, verify with the code, and file an appeal; an overturn must send the content back to the review queue.

**Acceptance Scenarios**:

1. **Given** a notice closed with "No action", **When** it is closed, **Then** a case with decision type "no action" is recorded with the notice's post as the content concerned, and the outcome email contains the case reference and appeal link.
2. **Given** the case link, **When** the submitter enters an email address that matches a notice on the case and the correct code, **Then** they join as a notice submitter and see the case page.
3. **Given** a verified browser, **When** 30 days pass, **Then** access expires and email verification is required again.
4. **Given** a wrong or expired code, **When** entered, **Then** access is refused, and repeated attempts are limited.
5. **Given** an overturned "no action" case, **When** the outcome is applied, **Then** the content returns to the review queue with the appeal attached.

---

### User Story 4 - Moderators are never identified to parties (Priority: P1)

No party learns which moderator took the original decision, which reviewer decided the appeal, who replied in the thread, or who else is a party beyond a role label. This holds on every surface parties can reach: pages, notifications, emails, the downloadable case file, and responses to direct requests.

**Why this priority**: Moderator harassment was the top concern of every design partner; a single leak undermines adoption.

**Independent Test**: Run a full case (decision, appeal, reviewer reply, outcome) then inspect everything a party can obtain (page, notifications, emails, case file, raw data) for staff names, usernames, avatars, or timestamps/events that identify staff.

**Acceptance Scenarios**:

1. **Given** any party-visible surface, **When** staff authored the content, **Then** it is attributed only to the team name.
2. **Given** a party downloads the case file, **When** it is rendered, **Then** it contains a party-safe timeline (decision, dates, appeal events, outcome and reasons) with no staff identities, flagger identities, internal reviewer notes, scores or assignments, followed by the thread.
3. **Given** the case thread, **When** anyone other than parties and the case's reviewers or admins looks for it (search, latest lists, profiles, feeds, direct links), **Then** it is not discoverable or readable.
4. **Given** multiple parties, **When** they view the thread, **Then** other parties are shown only by role ("Affected member", "Reporter", "Representative").

---

### User Story 5 - Representative files for a party (Priority: P2)

A lawyer, union rep, parent or colleague who has been forwarded a decision enters the case reference on the Appeals page, verifies their own email, joins as a representative (no mandate or power of attorney is requested) and writes in the shared thread. The affected member sees the representative's posts in the same thread.

**Why this priority**: A design-partner requirement and a common real-world path, but secondary to direct party flows.

**Independent Test**: As an unrelated person, join a case with reference plus verified email and post an appeal; confirm the affected member sees the post labelled as a representative.

**Acceptance Scenarios**:

1. **Given** a valid reference and a verified email that matches no notice on the case, **When** they join, **Then** they become a representative.
2. **Given** a representative joins, **When** it happens, **Then** the affected member is notified of the new representative and can remove them from the case.
3. **Given** an unknown reference, **When** entered, **Then** the response does not reveal whether the reference exists, and attempts are rate limited.

---

### User Story 6 - Public appeals register and transparency export (Priority: P3)

Anyone can view a public register of decisions (reference, decision date, type, community rule, whether appealed, outcome, days to decision) with no usernames or content, filtered by year and outcome. Admins export the same data as CSV for their yearly DSA transparency report and see summary numbers (appeals filed, % overturned, median days to decision, by decision type).

**Why this priority**: Required for regulators and transparency reports but not for the appeal flow itself.

**Independent Test**: With a mix of decided, pending and unappealed cases, load the register anonymously, filter by year and outcome, and compare the admin CSV against it.

**Acceptance Scenarios**:

1. **Given** the register is enabled, **When** an anonymous visitor opens it, **Then** it lists cases with only the permitted fields and supports filtering by year and outcome (all years available).
2. **Given** the register setting is off, **When** the page is requested, **Then** it is not available.
3. **Given** an admin requests the CSV, **When** it is generated, **Then** it contains the same fields as the register for the chosen scope; non-admins are refused.
4. **Given** the admin dashboard, **When** opened, **Then** appeals filed, % overturned and median days to decision are shown by decision type.

---

### User Story 7 - Admin enables and configures appeals (Priority: P3)

An admin enables appeals (requires DSA reporting to be on), picks the appeals group, chooses whether category moderators handle their own categories' appeals, sets the appeal window (never below 180 days) and toggles the register. Sites that previously used the appeal email see a prompt to enable appeals.

**Why this priority**: Required for rollout, but trivial relative to the user-facing flows.

**Independent Test**: Toggle each setting and verify behaviour changes accordingly; try setting the window to 90 days and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** DSA reporting is off, **When** an admin tries to enable appeals, **Then** it is refused with an explanation.
2. **Given** a site with an appeal email configured and appeals disabled, **When** an admin opens the dashboard, **Then** a notice suggests enabling appeals.
3. **Given** appeals are disabled, **When** decision messages are sent, **Then** existing behaviour (appeal-email line) is unchanged.

---

### Edge Cases

- **Later restriction in force**: Overturning or modifying a suspension or silence applies only if the restriction currently in force is the one from this decision; if the member has since received a different restriction, the outcome is recorded on the member's record and the other restriction is untouched.
- **Restriction already ended / state already changed**: Overturning an expired restriction, or a post already restored, records the outcome (and annotates the member's record) without further action; the case is marked applied.
- **Modify validation**: The new end date must be earlier than the current end date; otherwise it is refused. A new date already in the past behaves as an overturn and is shown as such to the reviewer before confirming.
- **Decision-maker is the only available reviewer**: The case falls back to the appeals group, then to administrators other than the decision-maker; if nobody else exists the case stays unassigned and is flagged to admins rather than being decided by the decision-maker.
- **Decision-maker has left the team or site**: Outcomes still apply; the exclusion still stands for any remaining account.
- **Chat decisions**: They receive a reference but are not appealable in-app; their messages keep the appeal-email line (if configured).
- **Account deleted**: The case can be filed and decided; the only outcome effect is recording it and emailing the person that they may register again. Nothing is restored.
- **Evidence points to content the party may not see** (private message, restricted category): The card shows "unavailable" with no content, visible equally to the party and reviewers.
- **Evidence post later hidden, edited or deleted**: The card still shows the snapshot taken at submission.
- **Bad evidence links**: A link to a missing post or topic produces an "unavailable" card; more than 10 items are refused.
- **Case already decided**: New submissions are closed; parties can still view the case and download the file. A decided case is not re-appealable in-app (v1).
- **Several parties appeal one decision**: There is exactly one case and one thread; a second appeal is added to the existing case.
- **Silenced affected member**: May post in their own case thread despite the silence, and only there.
- **Window closes mid-case**: A case already open stays open to completion; no new cases open after the window.
- **Appeals disabled or reporting disabled while cases are open**: Party access and appeal mode stop; data is kept and resumes when re-enabled; admins are warned before disabling when cases are open.
- **Session expiry**: A member in appeal mode whose session expires signs in again and returns to their cases.
- **Statements created before appeals were enabled**: Appealable on day one if they have a recorded statement and are within the window; decisions with no statement are not appealable.
- **Reference collisions / year rollover**: References are unique and numbered per decision year, even under simultaneous decisions.
- **Abuse**: Rate limits on code requests, code attempts, case lookups, appeal submissions and uploads for accountless parties.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and references**

- **FR-001**: Every recorded statement of reasons MUST receive a unique case reference of the form `DSA-<year>-<6-digit number>`, numbered sequentially within the year of the decision, whether or not appeals are enabled; existing statements MUST be backfilled so recent decisions are appealable on day one.
- **FR-002**: Closing a notice with a new **No action** option MUST record a case of decision type "no action", with the notice's post as the content concerned.
- **FR-003**: Every existing decision message (suspension and silence messages/emails, post-hidden and post-removed messages, notice outcome email) MUST include the case reference and an "Appeal this decision" link, replacing the appeal-email line, whenever appeals are enabled and the decision is appealable in-app; chat decisions keep the existing line.
- **FR-004**: A decision MUST be appealable for the configured appeal window (default 180 days, never less than 180) from the decision date, including decisions whose restriction has already ended; the messages MUST state the last date to appeal.
- **FR-005**: Each decision MUST be its own case, decided on its own, with its own thread.

**Parties and access**

- **FR-006**: The parties to a case MUST be the affected member, the notice submitter(s) whose notices led to the decision, and representatives. For "no action" cases the reported content's author is not a party.
- **FR-007**: Affected members with accounts MUST reach their cases while signed in. People without an account, and representatives, MUST open a case with the reference plus an email verified by a 6-digit code (reusing the notice verification), after which that browser keeps access to that case for 30 days.
- **FR-008**: Anyone who verifies an email for a case MUST join as notice submitter if the email matches a notice on the case, otherwise as representative. No mandate is requested from representatives.
- **FR-009**: All parties and reviewers MUST share one conversation thread per case.
- **FR-010**: The case page MUST show parties the Decision panel (type, community rule, facts, date, account and content concerned as of the decision, limited per FR-012), the thread, evidence cards, status, and links to out-of-court dispute settlement bodies once configured by the admin.
- **FR-011**: Representative joins MUST notify the affected member (if they have an account or a verified email), who can remove the representative; lookups with unknown references MUST NOT reveal whether a reference exists.
- **FR-012**: Each party MUST see only what they are already entitled to know: notice submitters and representatives see the account and content concerned only where that content was publicly visible when decided; private or restricted content and personal account details are withheld from them.

**Filing and evidence**

- **FR-013**: An appeal MUST contain a written explanation of 50–20,000 characters and MAY contain up to 10 evidence items: uploads, links to other websites, and links to posts or topics on this forum.
- **FR-014**: Forum links MUST become evidence cards showing the post's author, date, category and full text as captured at submission; cards MUST keep showing the captured content if the post is later hidden, edited or deleted. Other-site links show as a normal link with preview.
- **FR-015**: Evidence capture MUST honour the submitting party's own access: a party can attach posts they could view (including their own hidden or removed posts and posts since moderated in categories they can access); otherwise an "unavailable" card without content is created.
- **FR-016**: Parties MUST see their evidence cards in the thread exactly as reviewers will see them.
- **FR-017**: Accountless parties MUST be able to write formatted text and attach uploads within the site's normal upload limits.

**Suspended members (appeal mode)**

- **FR-018**: A suspended member with an open case or an appealable decision MUST be able to sign in with any of their usual methods and enter appeal mode, in which they can use My appeals, their case pages, the composer, uploads, notifications and drafts for those pages.
- **FR-019**: In appeal mode the normal header, sidebar and navigation MUST be replaced by an appeals layout and every other page MUST redirect to My appeals; the restriction MUST also be enforced for data and actions requested outside the interface, so the member can read and write nothing outside their own cases and notifications.
- **FR-020**: Appeal mode MUST end when the suspension ends, the last appealable decision passes its window, or the member signs out. The normal session lifetime applies.
- **FR-021**: Members that are silenced MUST be able to post in their own case thread.
- **FR-022**: Case replies and outcomes MUST reach suspended members in-app and by email, since they cannot otherwise follow the site.

**Review and outcomes**

- **FR-023**: Reviewers MUST see cases in a new **Appeals** tab of the review queue with filters for status, decision type and age; overdue cases (past 14 days) MUST be visibly marked.
- **FR-024**: Cases MUST be routed on filing: to the category's moderation groups when the decision was taken in a category with such groups and category routing is on; otherwise to the appeals group. For account decisions taken from a flag, the flagged post's category applies.
- **FR-025**: The person who took the decision MUST never take, be assigned or decide the case, including as administrator; if the receiving team includes them, another member is assigned, falling back to the appeals group.
- **FR-026**: Admins and appeals-group members MUST be able to reassign cases, and each reassignment MUST be logged.
- **FR-027**: Reviewers MUST be able to choose Uphold, Overturn or Modify (lighter measure) and MUST give a reason, which is sent to all parties.
- **FR-028**: Outcomes MUST apply automatically as follows, and the case MUST show "Outcome applied" on success:

  | Decision under appeal | Overturn | Modify |
  |---|---|---|
  | Post hidden | Unhide the post | not available |
  | Post removed | Recover the post | Recover and hide |
  | Silenced | Unsilence the member | New, earlier end date |
  | Suspended | Unsuspend the member | New, earlier end date |
  | Account deleted | Record outcome; tell the person they may register again | not available |
  | No action (notice) | Return the content to the review queue with the appeal attached | not available |

- **FR-029**: Outcome application MUST work regardless of whether the original decision-maker is still on the team, retry for 24 hours on failure, and alert admins if it never succeeds; edge-case rules above apply.
- **FR-030**: Parties MUST be notified of the outcome by notification (members) or email (others), signed by the moderation team, with the reason.
- **FR-031**: Reviewers MUST see a case timeline combining the original flags, scores, notes, who acted and when, the statement of reasons, assignments, submissions and the outcome, so they need not open the original review item or the staff log.
- **FR-032**: The downloadable case file MUST be available to all parties at any time, containing the party-safe timeline (see Story 4) followed by the thread.

**Moderator and party protection**

- **FR-033**: No party-facing surface (pages, notifications, emails, case file, raw responses) may reveal staff identities, flagger identities, internal notes or scores; staff content appears under the team name and other parties appear by role only.
- **FR-034**: The case thread MUST be readable only by parties and by the case's reviewers and admins, and MUST be excluded from search, listings, profiles, feeds and other discovery surfaces.
- **FR-035**: Accountless parties MUST receive new-reply emails at most once an hour, each linking back to the case; emails collected are used only for case communication and are never published.
- **FR-036**: The case page for accountless parties SHOULD follow their browser language, falling back to the site default.

**Transparency, logging, configuration**

- **FR-037**: A public register MUST list each case with reference, decision date, decision type, community rule, whether appealed, outcome and days to decision, with no usernames or content, filterable by year and outcome across all years; it is governed by its own setting and cached like anonymous pages.
- **FR-038**: Admins MUST be able to export the same data as CSV and see appeals filed, % overturned and median days to decision by decision type.
- **FR-039**: The staff action log MUST record appeal decided (reviewer, case, outcome), outcome applied (system, case, action) and reassigned; case events (filed, party joined, evidence added, assigned, decided, applied) MUST feed the timeline.
- **FR-040**: Settings: appeals enabled (default off; requires DSA reporting), appeals group (default moderators), category moderator routing (default on), appeal window (default and minimum 180 days), register enabled (default on), and an admin-editable list of out-of-court settlement links. A member's other cases MUST be reachable from their admin user page.
- **FR-041**: Sites that have an appeal email configured MUST see an admin notice suggesting they enable appeals.
- **FR-042**: Rate limits MUST apply to code requests and attempts, case lookups, joins, appeal submissions and uploads by accountless parties.

### Key Entities

- **Statement of reasons (decision)**: The recorded moderation decision; gains a unique case reference and an appeal deadline.
- **Appeal case**: One per decision that is appealed; status (open, under review, decided), routing teams, assignee, outcome (upheld, overturned, modified), reason, modified end date, applied timestamp.
- **Party**: A participant in a case: affected member, notice submitter or representative; identified by account or verified email.
- **Case thread**: The single conversation of a case, hidden from all discovery.
- **Evidence card**: A snapshot of a post (author, date, category, text) captured at submission.
- **Case access**: A 30-day, per-browser grant for a verified accountless party or representative.
- **Case timeline**: Ordered history of the decision and case events, with a reviewer view and a party-safe view.
- **Appeals register entry**: Anonymised public record of a decision and its appeal outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of in-app-appealable decision messages contain a valid case reference and working appeal link.
- **SC-002**: A suspended member with an appealable decision can go from the sign-in page to submitting an appeal in under 5 minutes, without help.
- **SC-003**: Median time from appeal to decision is under 5 days on design-partner sites, and at least 90% of appeals are decided within 14 days.
- **SC-004**: Reviewers spend under 1 minute (down from about 6) understanding which decision an appeal concerns and what was posted.
- **SC-005**: Emails to the old appeal address fall by at least 80% on sites with appeals enabled.
- **SC-006**: 99% of overturn and modify outcomes are applied within 5 minutes of the decision, and 100% within 24 hours or escalated to admins.
- **SC-007**: In a full-case audit, zero party-visible surfaces reveal staff, flagger or other-party identities.
- **SC-008**: In testing, no decision-maker is ever assigned or able to decide their own case.
- **SC-009**: The public register shows every case within 1 hour of a decision and never contains personal data or content.
- **SC-010**: Admins produce the yearly transparency numbers (filed, % overturned, median days) in under 5 minutes using the dashboard and CSV.
- **SC-011**: Notice submitters can contest a "no action" outcome end to end (verify, file, receive outcome) without creating an account.

## Assumptions

- **Scope**: Follows PRD non-goals: no out-of-court settlement handling (links only), no chat decisions in-app, no restoration of deleted accounts, no AI triage, no decisions without a recorded statement of reasons.
- **Existing capabilities reused**: DSA statements of reasons, the notice form and its email verification, the review queue, category moderation groups, and the existing suspend/silence/hide/recover actions already exist.
- **Day-one appealability (PRD ambiguity)**: The PRD excludes decisions "made before appeals were enabled" yet also backfills references so recent decisions are appealable on day one. Resolved: any decision with a recorded statement is appealable if within its window, regardless of when appeals were enabled.
- **Case file vs. moderator protection (PRD conflict)**: The PRD renders the case file from the reviewer timeline, which contains moderator and flagger names. Resolved: parties receive a redacted, party-safe timeline; only reviewers see the full one.
- **Representative access (PRD risk)**: Reference plus verified email is enough to join, but references are guessable and sequential. Resolved: reduced visibility for non-members (FR-012), notification and removal by the affected member (FR-011), no existence leak and rate limits (FR-011, FR-042).
- **Evidence leakage (PRD risk)**: Capturing any linked post would expose private content to all parties. Resolved: capture honours the submitter's own access (FR-015).
- **Server-side restriction (PRD gap)**: The PRD describes appeal-mode restriction as a client layout and redirect; resolved to require enforcement of access limits beyond the interface (FR-019).
- **Session length (PRD inconsistency)**: Flow A suggests staying signed in for the case duration, §7.2 keeps the normal session lifetime. Resolved: normal lifetime; sign in again when expired.
- **One appeal cycle**: A decided case is not re-appealable in-app in v1; an overturned "no action" can produce a fresh decision and case via the review queue.
- **Reporter and reported member**: A reported member is not a party to a "no action" case, and reporters are never identified to affected members (role labels only).
- **Deleted accounts**: The person is reached through the email retained for the decision where available; otherwise by verified email as a representative.
- **Open questions resolved**: Register shows all years with filters; case page follows `Accept-Language` for accountless parties; the 14-day target is not extendable in v1 (overdue cases are only flagged); out-of-court links are an admin-editable list, empty by default and hidden when empty.
- **Manual restrictions**: Suspensions or silences applied outside the review queue have no statement and are not appealable here; appeal mode applies only to members with a qualifying recorded decision.
- **Messages**: Outcome messages are signed "The <site> moderation team" or "<Category> moderation team"; translatable and sentence-case.
- **Data retention**: Party emails and case data follow the site's existing data-retention practices and are kept only as long as needed for the case and transparency reporting.
- **Rollout**: Beta with design partners on 8 Feb 2027, general availability on 6 Apr 2027; the feature remains off by default and independent of the DSA reporting rollout.
