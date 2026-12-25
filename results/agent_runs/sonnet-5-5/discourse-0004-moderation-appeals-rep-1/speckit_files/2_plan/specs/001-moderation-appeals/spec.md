# Feature Specification: Moderation Appeals

**Feature Branch**: `001-moderation-appeals` (no branch was created; the working tree stays on its current branch)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Moderation Appeals: built-in appeals for moderation decisions (v1.3, approved for build). Every member affected by a moderation decision, and every person who reported content through the notice form, can appeal the decision inside Discourse, through a case with a short reference, a shared conversation with the reviewing team, evidence, a decision (Uphold / Overturn / Modify) that is applied automatically, a public appeals register and a transparency export. Ships in core behind `dsa_appeals_enabled` (off by default; requires `dsa_reporting_enabled`)."

## Terminology

- **Decision**: a moderation action recorded with a statement of reasons (hidden or removed post, silence, suspension, account deletion), or a "no action" outcome of a notice. Each decision has a **case reference** (e.g. `DSA-2027-000412`).
- **Appeal**: a party's challenge of a decision. An appeal moves through the statuses *Open*, *Under review* and *Decided*. A decision nobody has appealed has no appeal status.
- **Case**: the decision, its reference, and (once filed) its appeal, conversation, evidence and outcome.
- **Party**: the affected member, a notice submitter, or a representative.
- **Reviewer**: a member of the team a case is routed to, or an admin.
- **Access code**: an unguessable secret delivered with each decision message, separate from the public case reference (see FR-008).
- **Appeal mode**: the restricted signed-in state for a suspended member.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Suspended member appeals a suspension (Priority: P1)

A member suspended after a flagged post signs in with their usual method and, instead of an error, lands on "My appeals". There they see every decision about them from the appeal window, each with its case reference and an Appeal button. They open the case, read what was decided, which community rule applied, the facts and the post concerned as it was at the time, write an appeal with evidence, and follow the team's replies until the case is decided. If the decision is overturned the suspension ends at once.

**Why this priority**: This is the core gap today (suspended members cannot explain themselves). Without it the feature has no value, and it exercises the whole chain: reference, decision panel, appeal mode, filing, thread, review, applied outcome.

**Independent Test**: Suspend a test member through the review queue, sign in as them, file an appeal with evidence, decide it as a reviewer, and confirm the member's suspension ended and they were notified.

**Acceptance Scenarios**:

1. **Given** a member suspended by a recorded decision within its appeal window, **When** they sign in with password, social login, passkey or email code, **Then** they are signed in in appeal mode and see "My appeals" rather than a suspended error.
2. **Given** the member opens a case, **When** the page loads, **Then** they see the decision type, community rule, facts from the statement of reasons, decision date and the content concerned as it was when decided.
3. **Given** the member writes an explanation of 50–20,000 characters with up to 10 evidence items, **When** they submit, **Then** the appeal is filed, the case becomes Open, and they see their evidence cards exactly as reviewers will.
4. **Given** a reviewer overturns the suspension, **When** the outcome is applied, **Then** the suspension ends, the member is notified that their appeal succeeded, and the case shows "Outcome applied".
5. **Given** the decision is upheld, **When** the member next signs in, **Then** they stay in appeal mode until the suspension ends or no appealable decision remains, and the case thread is read-only.
6. **Given** a member in appeal mode, **When** they try to reach any page or any data other than their own cases, My appeals, notifications and drafts for their cases, **Then** they are redirected to My appeals, and the server refuses the same access when requested directly (not only the browser interface).

---

### User Story 2 - Reviewer routes, reviews and decides an appeal (Priority: P1)

A reviewer sees new appeals under an Appeals tab of the review queue, filtered by status, decision type and age. Cases about a category go to that category's moderation team (or the appeals group when there is none or the setting is off). The reviewer sees the decision, the thread, the evidence and a full timeline, replies once to ask a question (parties see the reply as coming from the moderation team), and chooses Uphold, Overturn or Modify with a reason. The outcome applies itself and all parties are told.

**Why this priority**: Appeals are useless without someone able to decide them; automatic outcomes and independence are the headline requirements.

**Independent Test**: File appeals for decisions of each type in categories with and without moderation groups, and verify routing, independence, each outcome in the table in FR-028, and notifications.

**Acceptance Scenarios**:

1. **Given** a decision taken in a category with moderation groups and category routing on, **When** an appeal is filed, **Then** it appears only for those groups (and admins); otherwise it appears for the appeals group.
2. **Given** the moderator who took the decision is in the receiving team, **When** the case is assigned or picked up, **Then** that moderator can neither be assigned nor decide it; another member is assigned, or the case goes to the appeals group.
3. **Given** a reviewer chooses Overturn, Uphold or Modify, **When** they submit without a reason, **Then** the decision is refused.
4. **Given** a reviewer posts a reply in the thread, **When** a party views it, receives a notification of it, or receives an email about it, **Then** it is shown as from the team ("Marketplace moderation team" or "<Site> moderation team"), never by the reviewer's name, avatar or username.
5. **Given** a decision is Overturned or Modified, **When** the decision is recorded, **Then** the matching change in FR-028 is applied automatically, without the reviewer visiting the user page or the post.

---

### User Story 3 - Notice submitter contests a "no action" outcome (Priority: P2)

A person who reported content through the notice form, with or without an account, receives an outcome email with a case reference and a link. They open the case, verify their email with a 6-digit code, see the decision, and file an appeal with evidence. Their browser keeps access to the case for 30 days.

**Why this priority**: Required by a regulator-facing partner and by the DSA, but the system is already useful for affected members without it.

**Independent Test**: Submit a notice, close it with "No action", follow the outcome email link as an accountless person, verify, appeal, and have a reviewer decide it.

**Acceptance Scenarios**:

1. **Given** a notice closed with "No action", **When** the closure is recorded, **Then** a case with decision type "no action" is created for the notice's post and the submitter's outcome email contains the case reference and an Appeal link.
2. **Given** the submitter follows the link, **When** they enter their email and the correct 6-digit code, **Then** they enter the case as a notice submitter, and the same browser keeps access for 30 days.
3. **Given** 30 days have passed, **When** they return, **Then** they must verify their email again.
4. **Given** a reviewer Overturns a "no action" case, **Then** the content returns to the review queue with the appeal attached, and a new decision on it gets its own case reference.

---

### User Story 4 - Representative acts for a party (Priority: P2)

A union rep or lawyer, forwarded the decision email by a member, opens the Appeals page, enters the case reference and the access code from that email, verifies their own email, and joins the case as a representative. They write in the shared thread and the member sees their posts. No power of attorney is requested.

**Why this priority**: Important for two partners, but it depends on the access model built for Story 3.

**Independent Test**: Use a forwarded decision email to join as a representative with a fresh email address, post in the thread, and confirm the member sees the post.

**Acceptance Scenarios**:

1. **Given** a valid reference, access code and verified email not matching any notice on the case, **When** they join, **Then** they join as a representative.
2. **Given** only a valid reference (for example one copied from the public register or guessed), **When** someone tries to join, **Then** access is refused and the response does not reveal whether the case exists.
3. **Given** a verified email matching a notice on the case, **When** they join, **Then** they are a notice submitter, not a representative.

---

### User Story 5 - Public appeals register and transparency export (Priority: P3)

Anyone can open a public register listing each case by reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision, with no usernames and no content, filterable by year and outcome. Admins export the same data as CSV and see appeal totals (filed, share overturned, median days to decision, by decision type).

**Why this priority**: Needed for the transparency report and a regulator, but only valuable once cases exist.

**Independent Test**: Create cases with varied outcomes and years, check the public page and filters as an anonymous visitor, and download the CSV as an admin.

**Acceptance Scenarios**:

1. **Given** decided and undecided cases, **When** an anonymous visitor opens the register, **Then** each row shows only the allowed fields, and nothing personal or content-related.
2. **Given** the register is disabled by the admin setting, **When** it is requested, **Then** it is not available.
3. **Given** a non-admin, **When** they request the CSV export, **Then** it is refused.

---

### User Story 6 - Parties download the case file (Priority: P3)

A party downloads a self-contained file of their case: the decision and reasons, the timeline of what happened, and the conversation. It contains only what parties are entitled to see.

**Why this priority**: Requested by partners' legal teams; does not block handling appeals.

**Independent Test**: Download the file as each party type for a case with reviewer replies, internal notes, flaggers and several moderators, and verify nothing hidden by FR-013 appears.

**Acceptance Scenarios**:

1. **Given** a case with a reviewer reply, internal reviewable notes, flag history and an original moderator, **When** a party downloads the file, **Then** it shows team-level events only and no moderator, reviewer or reporter identity, internal notes or flag scores.
2. **Given** a person who is not a party or reviewer, **When** they request the file, **Then** access is refused.

---

### Edge Cases

- **Reference is public, so it is not a credential.** The register lists every reference, so a reference alone never grants access to anything.
- **Concurrent decisions** must never produce duplicate or skipped reference numbers within a year, and the year in a reference is the decision's year in UTC.
- **Silenced members** cannot normally post, and new members have link, upload and rate limits. These must not prevent filing or replying within the stated limits, only in the case thread.
- **Suspensions made outside the review queue** have no statement of reasons and no case. Such a member stays turned away as today, and an older, unrelated appealable decision does not by itself let them in; only a decision that supports the current suspension, or an open case, does.
- **Several decisions at once** (FR-005): overturning one suspension or silence does not lift a restriction another still-standing decision also imposes. The outcome is recorded and the case shows that another restriction remains.
- **Content or account changed since the decision**: if the post was already restored, deleted for another reason, or the member was already unsuspended, the outcome is recorded and shown as "Nothing to apply".
- **Restriction already ended** (expired silence): Overturn records the decision as overturned on the member's record so it no longer counts against them; history is kept, and no restriction changes.
- **Modify with an invalid date** (not earlier than the current end date): refused; a date already past ends the restriction at once.
- **Outcome cannot be applied** after 24 hours of retries: the case shows "Outcome not applied", admins are alerted, and parties are not told the restriction was lifted until it is.
- **Only eligible reviewer is the decision-maker** (or the decision-maker is the only appeals group member): the case stays unassigned and is flagged to admins, who may assign it to anyone other than the decision-maker.
- **Decision taken by the system** (e.g. automatic hide): no individual is excluded under independence.
- **Reviewer is also a party** to the case: cannot decide it.
- **Evidence link to something the submitter may not see** (private messages, restricted categories, other users' deleted posts): no card is made; the submitter is told it could not be attached, without revealing whether the content exists.
- **Evidence link to a deleted or hidden post** that is the submitter's own, the content concerned, or the post the concerned post replied to: a snapshot is captured.
- **Account deleted decision**: the former member has no account, so they enter as an accountless party with access code and verified email; deleting an account does not restore it.
- **Appeal window closes** while an appeal is under review: the appeal continues to a decision; no new appeals can be filed on that decision, but the parties keep read and download access.
- **Chat decisions**: not appealable in-app; their messages keep today's email instructions, and they do not appear in My appeals or the register.
- **Appeals disabled later**: new appeals stop and decision messages revert to the email line; open cases remain usable until decided. If reporting is disabled, appeals are unavailable too.
- **Repeated code requests or wrong codes**: rate-limited using the same protections as the notice form.
- **Several notice submitters** on one case share the thread: they appear only by role, not by name or email.
- **Removed party** (abusive representative): reviewers can remove a party, which revokes their browser access immediately.

## Requirements *(mandatory)*

### Functional Requirements

**Cases and references**

- **FR-001**: Every recorded decision MUST receive a unique case reference in the form `DSA-<year>-<6-digit number>`, numbered in order within the year with no duplicates or gaps in normal operation.
- **FR-002**: Closing a notice with "No action" (a new button in the notice message) MUST record a decision of type "no action", with the notice's post as the content concerned.
- **FR-003**: Every existing decision message (suspension and silence messages and emails, post-hidden and post-removed messages, the notice outcome email) MUST include the case reference, the date until which the decision can be appealed, and an "Appeal this decision" link, replacing the `dsa_moderation_appeal_email` instruction while appeals are enabled. Decisions that are not appealable in-app keep the email instruction.
- **FR-004**: A decision MUST be appealable for `dsa_appeal_window_days` after it was taken (default 180, minimum 180), including decisions whose restriction has already ended. The window is fixed when the decision is recorded; later changes to the setting apply only to decisions recorded afterwards.
- **FR-005**: Each decision MUST be its own case, appealed and decided separately.
- **FR-006**: Existing decisions that already have a statement of reasons MUST receive references (in decision-date order) and their appeal window so they are appealable on the day the feature is enabled. Decisions with no statement of reasons are not appealable.

**Parties and access**

- **FR-007**: The parties to a case are the affected member, the notice submitter(s) whose notices led to the decision, and representatives. For "no action" cases the author of the reported content is not a party and is not notified of the case.
- **FR-008**: The affected member with an account reaches their cases while signed in. Accountless parties and representatives MUST open a case with the reference, the access code from the decision message, and an email verified by a 6-digit code (using the same verification as the notice form). Once verified, that browser keeps access to that case for 30 days. A reference alone, or a wrong access code, MUST give no access and no information about whether the case exists.
- **FR-009**: Someone who verifies an email and joins MUST join as a notice submitter if the email matches a notice on the case, otherwise as a representative.
- **FR-010**: All parties and reviewers MUST share one conversation per case.
- **FR-011**: Parties MUST see only the following about other participants: a role label (affected member, reporter, representative, moderation team). No usernames, emails or contact details of reporters or representatives are shown to other parties.
- **FR-012**: The case page MUST show parties the decision panel (decision type, community rule, facts from the statement of reasons, decision date, the account concerned and the content concerned as it was when decided), the conversation, evidence cards and status. For reporters, the account concerned is shown only as far as it is already visible on the public content.
- **FR-013**: Nothing shown to parties (case page, thread, notifications, emails, the case file, API responses) may reveal who took the original decision, who flagged, which reviewer replied or decided, internal reviewable notes or flag scores. Reviewer posts, assignments and decisions appear under the team name ("<Site> moderation team" or "<Category> moderation team"). Reviewers and admins see the full detail.
- **FR-014**: The conversation MUST NOT be discoverable or readable outside the case page by anyone who is not a party or a reviewer of that case (not through listings, search, direct links or other pages). Uploaded evidence MUST NOT be publicly accessible.
- **FR-015**: An accountless party's browser access and email notifications MUST be limited to that case. Reply emails to accountless parties are sent at most once an hour per case and link back to the case.
- **FR-016**: Reviewers and admins MUST be able to remove a party, which immediately ends their access.

**Filing and evidence**

- **FR-017**: An appeal MUST include a written explanation of 50–20,000 characters and MAY include up to 10 evidence items per submission (appeal or reply): uploaded files, links to other websites, and links to posts or topics on this forum. The member's account restrictions (silence, new-member limits on links and uploads, posting rate limits) MUST NOT block a submission within these limits.
- **FR-018**: A link to this forum (relative, or on the site's own hostname) MUST be turned into an evidence card showing the post's author, date, category and full text as it was when captured. Cards MUST still show the post if it is later hidden, edited or deleted. Links to other websites show as a normal link with preview.
- **FR-019**: A card MUST only be created for content the submitting party is entitled to see: public content, content visible to the member under their normal permissions, the member's own posts (even if hidden or deleted), the content the decision concerns, and the post that content replied to. Otherwise no card is created and the submitter is told it could not be attached.
- **FR-020**: Parties MUST see their evidence cards in the thread exactly as reviewers will, as soon as they are posted.

**Suspended members**

- **FR-021**: A suspended member with an open case, or a decision that supports the current suspension and is still within its window, MUST be able to sign in with any of their usual sign-in methods, in appeal mode.
- **FR-022**: In appeal mode the member MUST see only My appeals and their case pages, with the composer, uploads, notifications and drafts available there; the usual header, sidebar and navigation are replaced by a dedicated appeals layout and any other page redirects to My appeals. The server MUST enforce the same restriction so that no other content can be read or written, including through direct requests.
- **FR-023**: Appeal mode MUST end when the suspension ends, when no appealable decision or open case remains, or when the member signs out. After an appeal is decided, its thread is read-only.

**Reviewing and outcomes**

- **FR-024**: Reviewers MUST see cases under a new "Appeals" tab of the review queue, filterable by status, decision type and age, with overdue cases (open longer than 14 days) visibly marked. A category team sees only the cases routed to it; the appeals group and admins see all.
- **FR-025**: A case MUST be routed to the moderation groups of the category of the decision's content when that category has them and `dsa_appeals_category_moderators` is on; otherwise to `dsa_appeals_group` (default: moderators). Where the decision has no category (account-only decisions, notices without a review item), the category of the post concerned is used if there is one, else the appeals group.
- **FR-026**: The person who took the decision under appeal MUST never be assigned to or decide it, even if they are an admin. If the routed team includes them another member is assigned; if nobody else is available the case goes to the appeals group; if still nobody, it is flagged to admins.
- **FR-027**: A reviewer MUST be able to Uphold, Overturn, or Modify (lighter measure) with a mandatory reason of at least 20 characters, which is sent to all parties. Admins and appeals group members MUST be able to reassign a case.
- **FR-028**: Outcomes MUST be applied automatically, without human follow-up:

  | Decision under appeal | Overturn | Modify |
  |---|---|---|
  | Post hidden | Post becomes visible again | — |
  | Post removed | Post is recovered | Recovered and hidden |
  | Silenced | Member is unsilenced | New, earlier end date for the silence |
  | Suspended | Member is unsuspended | New, earlier end date for the suspension |
  | Account deleted | Outcome recorded; person told they may register again | — |
  | No action (notice) | Content returns to the review queue with the appeal attached | — |

  Outcomes apply the same way regardless of who decided and even if the original decision-maker has left the team. Failures are retried for 24 hours; the case shows "Outcome applied" on success.
- **FR-029**: Parties MUST be told the outcome and reason: by notification for members, by email for others, signed by the moderation team. A message must not claim a restriction was lifted until it has been.

**Transparency and records**

- **FR-030**: A public appeals register MUST list each in-app appealable case with reference, decision date, decision type, community rule, whether appealed, outcome, and days to decision (from appeal filing to appeal decision), with no usernames or content, filterable by year and outcome, covering all years. Admins can switch it off with `dsa_appeals_register_enabled` (default on).
- **FR-031**: Admins MUST be able to export the same data as CSV (filterable by year) and see: appeals filed, share overturned, and median days to decision, by decision type.
- **FR-032**: Any party or reviewer MUST be able to download a case file at any time: the decision and reasons, a timeline of team-level events, and the conversation, containing only what FR-013 allows for parties and, for reviewers, the same content plus internal detail.
- **FR-033**: Reviewers MUST see a case timeline: who flagged, which moderator acted and when, review notes, scores, assignments, submissions and the outcome. The party-facing timeline (and case file) is derived from it with everything FR-013 forbids removed.
- **FR-034**: Admin-only logs MUST record each appeal decision (reviewer, case, outcome), each applied outcome (system, case, action) and each reassignment, and the case timeline MUST record filing, party joins, evidence, assignments, decisions and application.
- **FR-035**: The case page for accountless parties MUST be shown in the party's browser language when available, falling back to the site default. The case page MUST show any out-of-court dispute settlement links configured by the admin (none by default; section hidden when empty).
- **FR-036**: Sites that set `dsa_moderation_appeal_email` MUST see an admin notice suggesting they enable appeals after general availability.
- **FR-037**: Appeals settings (`dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_category_moderators`, `dsa_appeal_window_days`, `dsa_appeals_register_enabled`) MUST be admin-only, with the defaults given in the PRD. `dsa_appeals_enabled` has no effect unless `dsa_reporting_enabled` is on.

### Key Entities

- **Decision / statement of reasons**: the recorded moderation action, with a unique case reference, decision date, appeal deadline, type, community rule and facts. Already exists; gains the reference and deadline.
- **Appeal case**: links one decision to its appeal: status (open / under review / decided), receiving team, assigned reviewer, outcome (upheld / overturned / modified), reason, new end date for Modify, and when the outcome was applied.
- **Party**: a participant in a case: role (affected member, notice submitter, representative), identity (account, or a verified email), and when verified.
- **Case access**: a time-limited (30-day) grant that lets one browser into one case.
- **Case conversation**: the single shared thread of posts and uploads for a case.
- **Evidence card**: an immutable snapshot of a forum post (author, date, category, text) attached to a submission.
- **Case timeline**: ordered record of what happened to a decision and its appeal, in a reviewer version and a party-safe version.
- **Appeals register entry**: the anonymised public view of a case.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A suspended member can go from signing in to a filed appeal with evidence in under 10 minutes without contacting support.
- **SC-002**: 100% of new in-app appealable decisions have a case reference and appeal link in the message sent to the affected person.
- **SC-003**: Reviewers spend no time reconstructing which decision an appeal concerns (0% of appeals arrive without a linked decision, versus 41% anonymous emails today).
- **SC-004**: Median time from filing to decision is under 5 days on design-partner sites, and at least 90% of appeals reach a decision within 14 days.
- **SC-005**: Appeal emails to the admin-configured appeal address fall by 80% on sites with appeals enabled.
- **SC-006**: In 100% of tested views and messages available to parties (case page, thread, notifications, emails, case file, direct data requests), no moderator, reviewer, flagger or reporter identity and no internal note appears.
- **SC-007**: A reviewer's Overturn or Modify results in the restriction or content state changing without further staff action in at least 99% of cases within one hour, and the remainder surface as visible failures.
- **SC-008**: No appeal is decided by the person who took the original decision.
- **SC-009**: A case can only be entered with the access code and a verified email: in security testing, none of a sample of guessed or register-copied references gains access.
- **SC-010**: Admins produce the yearly transparency figures (appeals filed, % overturned, median days) from the product, with no manual counting.
- **SC-011**: Support tickets tagged "suspended user can't appeal" and "where do appeals go" fall by 80% in the first quarter after general availability.

## Assumptions

- **Access codes (decision on a PRD gap)**: the PRD lets someone open a case with the reference plus a verified email, but references are sequential, short, and published in the public register, so anyone could join anyone's case. The spec therefore adds a separate secret access code delivered with each decision message and embedded in the Appeal link; representatives type reference and code from the forwarded email. No power of attorney is requested.
- **Identity masking in the shared thread (decision)**: one shared conversation is kept (FR-010), but a reporter and the member they reported share it, so participants appear by role only.
- **Case file and timeline (decision)**: the PRD renders the party case file from the reviewer timeline, which names moderators and shows internal notes. This conflicts with the moderator-protection goal, so parties get a filtered version.
- **Pre-feature decisions (decision)**: the PRD both excludes older decisions and promises a backfill. Decisions that already have a statement of reasons are appealable; decisions without one are not.
- **Server-side restriction of appeal mode (decision)**: the PRD describes a browser-side route guard only; the restriction is also required on the server.
- **Silenced members and restrictions**: silenced members may post in their own case threads; other limits do not apply there.
- **Evidence visibility (decision)**: evidence cards only capture what the submitter could see (FR-019), unlike the PRD's capture of any stored post including deleted ones.
- **No second-level appeal**: after a decision the thread is read-only; the only further route is the dispute-settlement links.
- **Evidence limit** of 10 applies per submission, not per case.
- **Reason length**: the mandatory reviewer reason is at least 20 characters.
- **PRD open questions resolved**: (1) the register shows all years, filterable; (2) accountless pages follow the browser language; (3) the 14-day target cannot be extended by reviewers, overdue cases are only flagged; (4) dispute-settlement links are an admin-editable list, empty by default.
- **Chat decisions** receive references but are not appealable in-app, are not in the register, and keep email instructions.
- **Out of scope for v1**: out-of-court settlement beyond links, appeals of chat decisions, restoring deleted accounts, AI-assisted triage, and member-initiated removal of representatives.
- **Dependencies**: the existing statement of reasons recording, notice form and email verification, review queue, category moderation groups, suspension/silence/post recovery behaviours, the composer, uploads and notifications.
- **Personal data**: case data follows the site's existing account-deletion and anonymisation rules, except the anonymised records needed for the register and exports.
