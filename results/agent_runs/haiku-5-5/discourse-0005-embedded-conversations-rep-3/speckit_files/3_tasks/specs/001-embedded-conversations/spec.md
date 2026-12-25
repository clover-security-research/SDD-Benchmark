# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations` (spec directory name; no git branch is created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments' (Approved for build, v1.2)"

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Signed-in host reader comments under an article (Priority: P1)

A reader who is already signed in on a host site (a newspaper, a company blog, a course platform) reads an article that has Discourse comments embedded under it. The reader is recognised as a forum participant without any extra sign-in step, sees a comment box under the existing comments, and posts a comment without leaving the page. The comment appears under the reader's forum identity (username, avatar, badges, trust level) with no second account created when the reader already has one.

**Why this priority**: This is the core value of the feature. Today only 3.1% of readers who click "Continue discussion" post; removing the new tab, the second sign-up and the cookie prompt is what the feature exists to deliver. Without it nothing else in the feature is useful.

**Independent Test**: On a host with commenting turned on, sign in as a reader on the host site, open an article, post a comment in the embedded comment box, and confirm the comment appears immediately under the reader's forum account, with no new tab, no sign-up form and no browser cookie prompt.

**Acceptance Scenarios**:

1. **Given** a host with commenting on and a reader who is signed in on the host site, **When** the reader opens an article of that host, **Then** the comment list is shown with a comment box that names the reader's forum username (e.g., "Commenting as ana_k").
2. **Given** the signed-in reader submits a comment in the box, **When** the submission succeeds, **Then** the comment appears in the list immediately, under the reader's forum account, without a page reload or a new tab.
3. **Given** a reader who already has a forum account with the same email address as the host-site account, **When** the reader first comments from the embed, **Then** the comment is posted under that existing account and no second account is created.
4. **Given** a reader who is new to the forum, **When** the reader first comments from the embed, **Then** a forum account is created from the host-supplied name and email (email treated as verified), with a username suggested from the name, and the comment is posted under it.
5. **Given** a reader who is not signed in on the host site, **When** the reader opens an article of that host, **Then** the reader sees the comments as a visitor does today and a "Sign in to comment" action that leads to the host's sign-in page.
6. **Given** a host with commenting off, **When** a signed-in reader opens an article, **Then** no comment box is shown and the comments remain readable.

---

### User Story 2 - Reader continues the discussion on the forum already signed in (Priority: P1)

A reader who has been reading or commenting in the embed selects "Open full discussion" to continue on the forum for reactions, polls and other features the embed does not offer. The forum opens on the same topic already signed in as the same account the reader uses in the embed, so the reader does not sign up or sign in again.

**Why this priority**: Without it, readers who need features beyond the embed would hit a second sign-in, which is the friction the feature removes. It is also the only way the embed and the forum stay one identity for the reader (Goal G2).

**Independent Test**: As a host reader who has commented in the embed, select "Open full discussion" and confirm the forum opens on the topic and shows the reader signed in as the same username.

**Acceptance Scenarios**:

1. **Given** a host reader with a linked forum account, **When** the reader selects "Open full discussion", **Then** a new tab opens on the topic and the reader is signed in as that account without entering credentials.
2. **Given** a reader whose embed session has expired or whose host sign-in is no longer valid, **When** the reader selects "Open full discussion", **Then** the reader is taken to the topic as a visitor, and the embed prompts them to sign in on the host site.
3. **Given** a reader who is already a forum member and signed in on the forum in the same browser, **When** the reader opens the topic from the embed, **Then** the reader remains signed in as their existing account (no second account is created).

---

### User Story 3 - Members-only articles keep members-only comments (Priority: P1)

An article whose topic lives in a read-restricted category shows its comments only to readers who can read that category. Everyone else sees the comment count and a teaser inviting them to join the conversation, and no comment text or commenter identities.

**Why this priority**: Subscriber-only content is a legal and commercial commitment for publishers (27 support tickets ask for this). Showing restricted comments to the wrong audience would be a data exposure, so this must ship with the first release of commenting.

**Independent Test**: Put an article's topic in a category readable only by a specific group, then load the article as (a) a member of that group, (b) a signed-in reader outside the group, and (c) a visitor, and confirm that only (a) sees the comments and the comment box.

**Acceptance Scenarios**:

1. **Given** an article whose topic is in a category readable only by group G, **When** a reader who is in G opens the article, **Then** the comments and the comment box are shown.
2. **Given** the same article, **When** a signed-in reader who is not in G opens it, **Then** the embed shows the comment count and the text "Members can join this conversation" and does not show comment text, commenter names or the comment box.
3. **Given** the same article, **When** a visitor who is not signed in on the host site opens it, **Then** the embed shows the same teaser as for a non-member and no comment content.
4. **Given** a reader who is added to group G after the article was last viewed, **When** the reader loads the article again, **Then** the comments are shown.
5. **Given** a reader who is removed from group G, **When** the reader next loads the article, **Then** the comments are no longer shown and the teaser appears.

---

### User Story 4 - Desk sets up and runs its own host (Priority: P2)

A host team lead (for example, the owner of a newspaper desk's group) opens **Embedding** from their user menu, selects the host, and sets it up without involving a forum admin: generates or rotates the sign-in key, turns commenting on or off, sets the sign-in address, chooses the category new articles go into, and sees the status of the article feed. Admins still create each host and name its team, and group owners manage the team's membership in the usual way.

**Why this priority**: Admins of large publishers (e.g., 14 desks at one publisher) are the bottleneck for every key, category and setting change. Self-service unlocks scale, but it depends on the reader sign-in and comment flows of stories 1–3.

**Independent Test**: As a member of a host team (not staff), open the host from the user menu, generate a sign-in key, turn commenting on, change the category to another category the team may post in, and confirm each change is saved and shown without any admin action. Separately, confirm a user outside the team cannot open the host page.

**Acceptance Scenarios**:

1. **Given** an admin has named group G as the team of host H, **When** a member of G opens the host page, **Then** H appears under "Embedding" in their user menu.
2. **Given** a host team member on the host page, **When** they generate a sign-in key, **Then** the key is shown once in full and can be copied; later visits show only that a key exists.
3. **Given** a host team member who rotates the sign-in key, **When** the rotation completes, **Then** the previous key still works for 1 hour and the new key works immediately.
4. **Given** a host team member, **When** they change the category to one the team can create topics in, **Then** new articles from that point are created in the new category, and articles already imported are not moved unless the team changes them.
5. **Given** a host team member, **When** they try to choose a category the team cannot create topics in, **Then** the change is refused with a clear message.
6. **Given** a user who is not a member of the team and not an admin, **When** they open the host page, **Then** access is refused.
7. **Given** an admin, **When** they create a host or change its team, **Then** the change is recorded in the staff action log.
8. **Given** a host with no team named, **When** the host is viewed, **Then** it keeps working as before, and commenting stays off until a team member or admin turns it on.

---

### User Story 5 - Desk moderates the comments under its articles (Priority: P2)

Members of a host team moderate comments under their host's articles using the same tools forum category moderators have: review queue, flags, hide, delete, close, pin and unlist. They do not need forum-wide moderator rights and forum moderators are not required to act on the host's comments.

**Why this priority**: 58 support tickets ask for editors to moderate their own comments. Moderation is what makes self-service safe for hosts, but it builds on story 4's team model.

**Independent Test**: Flag a comment on an article in the host's category, then as a host team member (not staff) confirm the flag is in the review queue and that hiding the comment and closing the topic work; as a user outside the team, confirm the same actions are not available.

**Acceptance Scenarios**:

1. **Given** a reader flags a comment under an article in the host's category, **When** a team member opens the review queue, **Then** the flag is listed for them.
2. **Given** a team member, **When** they hide, delete, close, pin or unlist a topic or post under the host's category, **Then** the action succeeds and is recorded in the staff action log and review history.
3. **Given** a host whose team is changed from group G1 to group G2, **When** the change is saved, **Then** G2 gains moderation of the host's category and G1 loses it, unless G1 still moderates the same category through another host.
4. **Given** a host whose category is changed, **When** the change is saved, **Then** the team's moderation moves to the new category.
5. **Given** a host is deleted or loses its team, **When** the change is saved, **Then** the team no longer moderates that category, unless another host with the same team still uses the category.

---

### User Story 6 - New articles get comments as soon as they are published (Priority: P2)

A host team sets an article feed (RSS, Atom or sitemap) for its host. When a new article is published, a topic for it is created automatically within about 15 minutes, so readers can comment from the first moment. The host page shows the result of the last check, so a team can diagnose a feed that is not picked up without asking an admin.

**Why this priority**: "New articles don't appear until someone visits" is a top-five embedding ticket (33). It is essential for the publisher workflow but is separable from reader commenting.

**Independent Test**: Set a feed URL for a host, publish a new article with a link on that host, and confirm a topic exists for it within 15 minutes; then break the feed URL and confirm the host page shows a failure status with a response excerpt.

**Acceptance Scenarios**:

1. **Given** a host with a feed URL, **When** a new entry whose link belongs to the host appears in the feed, **Then** a topic for it is created within 15 minutes and the article's comments are open.
2. **Given** a feed entry whose link does not belong to the host, **When** the feed is checked, **Then** no topic is created for it.
3. **Given** a previously imported article whose title or content changed in the feed, **When** the feed is checked, **Then** the topic's first post is updated and the existing comments are kept.
4. **Given** a feed that returns an error or cannot be parsed, **When** the check runs, **Then** the host page shows the time of the check, the HTTP status, the number of entries (zero), and the first 2,000 characters of the response.
5. **Given** a host marked as an intranet host, **When** its feed or articles are on a private network, **Then** the feed is checked and its articles are imported, and the host's articles remain unreachable from the public internet.
6. **Given** a feed with more than 100 new entries, **When** the check runs, **Then** at most 100 new entries are imported in that check and the rest are picked up in later checks.

---

### User Story 7 - Host team reviews activity and exports commenters (Priority: P3)

A host team member sees how their host is doing on the host page: comments per article and active commenters over the last 30 days. They can download a CSV of readers who commented in a chosen period, with the same columns as the admin user export plus the number of comments and the last comment date, so they can match commenters to their own subscriber records. They never see readers' email addresses or IP addresses.

**Why this priority**: Useful for desks and subscription teams, but not required for readers to comment or for moderation to work.

**Independent Test**: As a host team member, open the host page after some comments exist, confirm the per-article counts and 30-day active commenter count, download the commenter CSV, and confirm the file has the required columns and no email or IP column.

**Acceptance Scenarios**:

1. **Given** comments on a host's articles in the last 30 days, **When** a team member opens the host page, **Then** comments per article and the number of active commenters are shown.
2. **Given** a team member, **When** they download the commenter list for a chosen period, **Then** the CSV has one row per commenter with username, name, avatar link, and the comment count and last-comment date, and no email address or IP address.
3. **Given** a download of the commenter list, **When** it completes, **Then** the download is recorded in the staff action log.

---

### Edge Cases

- A reader's host-site account is later given a different email address: the reader stays linked to the forum account created or matched first; the forum does not silently merge or move accounts.
- A reader's token email matches a forum account that is suspended or inactive: the reader is not signed in and sees the visitor view with an explanation to contact the forum admins; no new account is created for the same email.
- Two host readers with the same email on different hosts: each host reader (host + reader id) is linked separately, but both resolve to the same forum account if the email matches.
- A reader's token has expired while they are reading: they keep seeing the comments as a visitor and are asked to sign in on the host site again; an already-submitted comment is not lost.
- A reader submits a comment on a topic that was closed, hidden or moved after the page was loaded: the submission is refused with a clear message and the list is refreshed.
- A reader submits a comment while below the trust-level or rate limit: the same limits as on the forum apply and the message says so.
- A reader submits a comment after the host has turned commenting off (but after the page was loaded): the submission is refused, no comment is created, and the comment box is removed.
- The sign-in key is rotated while a reader's session is active: per the Assumptions, the reader stays signed in until their session expires.
- A host team member is removed from the team while they have the host page open: their next action is refused.
- A category used by a host is deleted or made read-restricted: the host page shows a warning, and articles stop accepting comments from readers outside the category's groups.
- The same article link appears in two hosts' feeds: the article is attached to the first host that imported it; the second host does not get a duplicate topic.
- A feed entry has no title or an unreadable body: the topic is created with the available text, or skipped with a note in the feed status if no usable content exists.
- A feed contains more than 5 MB: the check fails with a size error shown in the feed status.
- Comment pages under heavy front-page traffic: the comment list may be up to one minute old, but a reader's own new comment is shown to them immediately.

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

**Reader sign-in**

- **FR-001**: The system MUST accept a signed reader token from a host site and use it to identify the reader in the embedded conversation, provided the token is signed with that host's current or previous sign-in key.
- **FR-002**: The system MUST reject a reader token that is unsigned, signed with an unknown or expired key, names a different host, or is past its expiry; a rejected token MUST leave the reader as a visitor.
- **FR-003**: A reader token MUST be valid only until its stated expiry, and that expiry MUST be no more than 24 hours after its issue time by default; administrators MAY lower or raise this limit to a maximum of 168 hours.
- **FR-004**: On the first valid use of a token, the system MUST link the host's reader identity to one forum account: the existing account with the same email if one exists, otherwise a newly created account using the token's name and email, with the email treated as verified and a username suggested from the name.
- **FR-005**: The reader's avatar MUST be taken from the token when the account is created and whenever the token supplies a changed avatar.
- **FR-006**: A reader who is not signed in on the host site MUST see the comments as a visitor and a "Sign in to comment" action that opens the host's sign-in address (or the host's sign-in callback where the host page supplies one).
- **FR-007**: A reader MUST be able to open the forum topic from the embed already signed in as their linked account, without entering credentials, when they are signed in on the host site.

**Commenting**

- **FR-008**: When commenting is on for a host and the reader is signed in, the system MUST show a comment box under the comments that names the reader's forum username.
- **FR-009**: A signed-in host reader MUST be able to comment on any article of a host with commenting on, regardless of whether the reader is in the groups that may create topics in the article's category. This is the only permission exception to the forum's normal rules for creating posts; the forum's trust-level, rate-limit, length and spam rules still apply.
- **FR-010**: Comments MUST be written in Markdown and be subject to the same length, rate-limit, spam and watched-word checks as a forum post by the same account.
- **FR-011**: A new comment MUST appear in the commenter's view immediately from the create response, without waiting for the comment list to refresh.
- **FR-012**: A reader MUST be able to edit or delete their own embedded comments for as long as they could do so for the same post on the forum.
- **FR-013**: Comments MUST appear in post order, with no nested replies, reactions, likes, polls or uploads in the embed.

**Members-only articles**

- **FR-014**: For an article whose topic is in a category the reader's forum account cannot read, the system MUST NOT show comment text, commenter names, avatars or the comment box; it MUST show only the comment count and the text "Members can join this conversation".
- **FR-015**: Read permission for a reader MUST be determined on each load of an article, so changes to a reader's group membership or to a category's permissions take effect on the next load.
- **FR-016**: Visitors (not signed in on the host site) MUST see the same restricted view as a non-member for restricted articles.

**Host teams and host administration**

- **FR-017**: Admins MUST be able to create and delete embeddable hosts, and to name or change the host team (one group) for each host; a host has at most one team, and a group may be the team of several hosts.
- **FR-018**: A member of a host's team MUST be able to see the host under "Embedding" in their user menu and open its host page; no other user MUST be able to open that host page.
- **FR-019**: A host team member, and an admin, MUST be able to on the host page: generate the sign-in key; rotate it; turn commenting on or off; set the sign-in address; set the article feed address and the intranet flag; choose the category new articles go into; see the feed status; and download the commenter list.
- **FR-020**: A newly generated or rotated sign-in key MUST be shown in full once, and MUST NOT be shown again after the host page is left.
- **FR-021**: When a sign-in key is rotated, the previous key MUST remain valid for 1 hour and then stop being accepted.
- **FR-022**: A host team member MUST be able to choose only categories in which the team's members can create topics; any other choice MUST be refused with a message.
- **FR-023**: Team membership MUST be managed through the usual group management for the team group; the host page MUST NOT offer a separate membership list.
- **FR-024**: A host with no team, or with commenting off, MUST keep working as it does today; commenting MUST stay off until a team member or admin turns it on.

**Moderation**

- **FR-025**: Members of a host's team MUST be able to moderate topics and posts in the host's category with the same tools a category moderator has, including the review queue, flags, hide, delete, close, pin and unlist.
- **FR-026**: When a host's team or category changes, the moderation rights of the team MUST follow the change; the previous team MUST lose rights for that category unless another host with that category and a different team still gives it rights.
- **FR-027**: Moderation actions taken by a host team MUST be recorded in the staff action log and review history in the same way as category moderator actions.
- **FR-028**: Moderation notices shown to readers MUST say "the moderators" and MUST NOT name the host team (see Assumptions).

**Article feed**

- **FR-029**: When a feed address is set, the system MUST check the feed about every 15 minutes (administrators may change this, but not below 5 minutes) and create topics for new entries whose link belongs to the host.
- **FR-030**: A changed entry MUST update the first post of its existing topic and MUST NOT create a second topic.
- **FR-031**: The system MUST accept RSS 2.0, Atom 1.0 and sitemap XML feeds with last-modified dates; feeds larger than 5 MB MUST be rejected with a status message, and no more than 100 new entries MUST be imported per check.
- **FR-032**: The host page MUST show the time of the last feed check, its HTTP status, the number of entries found, and the first 2,000 characters of the response.
- **FR-033**: A host marked as an intranet host MUST be able to have its feed checked and its articles imported from a private network, while every other host keeps the normal restrictions on the addresses it may read.

**Reporting and privacy**

- **FR-034**: The host page MUST show comments per article and the number of active commenters over the last 30 days.
- **FR-035**: A host team member MUST be able to download a CSV of commenters for a chosen period, one row per reader, with the same columns as the admin user list export plus the comment count and the last-comment date.
- **FR-036**: No host team member MUST be shown or exported any member's email address or IP address, at any point, through the host page, the commenter list, comments or moderation views.
- **FR-037**: The host team MUST see readers' public profile details (username, name and avatar) and the content they wrote on the host's articles, and nothing else about readers.

**Rollout and configuration**

- **FR-038**: All of this behaviour MUST be off unless an admin turns on the embedded conversations setting; with it off, embedded comments behave exactly as they do today.
- **FR-039**: Administrators MUST be able to set the reader token maximum age (default 24 hours, max 168), the feed check interval (default 15 minutes, min 5), and the minimum trust level for the comment box (default 0).
- **FR-040**: Changes made by host teams to a host's settings MUST be recorded in the staff action log with the fields changed, and downloads of the commenter list MUST be recorded too.

### Key Entities

- **Embeddable Host**: A site or section (e.g., `culture.example.com`) whose articles show Discourse comments. Holds its category, its host team, its sign-in key state, commenting on/off, its sign-in address, its article feed status and whether it is an intranet host.
- **Host Team**: An ordinary forum group named by an admin for one or more hosts. Its members run the host and moderate its comments; membership is managed through the group.
- **Host Reader**: A reader identified by the host site (host + the reader's id there), with the email, name and avatar supplied in the token. Linked to exactly one forum account.
- **Forum Account**: The reader's forum identity (username, avatar, badges, trust level). A host reader's comments and edits appear under it, and a reader can have one account across all hosts where their email matches.
- **Reader Token**: A short-lived, signed credential the host site issues for a signed-in reader, naming the host, the reader's id, email, name, avatar, issue time and expiry.
- **Embed Session**: The temporary state that keeps a reader signed in to the embed for the life of their token. It is not a forum login and does not allow access to any forum page other than those the embed uses.
- **Article Feed**: The RSS, Atom or sitemap address for a host, with the result of its last check.
- **Commenter List**: A period-based list of readers who commented on a host's articles, with counts and last-comment dates, exported as CSV.

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: On partner hosts, at least 8% of readers who open the discussion from an article go on to post a comment, up from 3.1% today.
- **SC-002**: A signed-in host reader can post a comment under an article in no more than 2 steps and without opening a new tab, signing up, or being shown a browser cookie prompt, in 100% of supported browsers.
- **SC-003**: Support tickets tagged "embedding" about commenting, host login, moderation and new-article visibility fall by 50% compared with the two quarters before launch.
- **SC-004**: The comment page for an article loads in under 300 milliseconds for 95% of requests, measured over a 24-hour period at production traffic levels.
- **SC-005**: An article on a publisher's front page that receives 40,000 views per minute does not cause a measurable increase in forum load compared with the same page before launch.
- **SC-006**: A new article published on a host with a feed has its comments open within 15 minutes of publication in at least 95% of checks.
- **SC-007**: A host team can complete setup (sign-in key, commenting on, feed, category) without any forum admin action, in 100% of the design-partner trials.
- **SC-008**: In 100% of tests of restricted articles, a reader outside the category's read permissions sees no comment text, commenter identity or comment box.
- **SC-009**: In 100% of exports and host-team views tested, no member's email address or IP address is shown or included.

## Assumptions

- **Decision: key rotation and sessions (PRD open question 1).** Rotating a host's sign-in key does not end reader sessions already in progress; they run to their token expiry. This matches the PRD's leaning and the monthly rotation pattern of the design partners. The old key is still accepted for 1 hour after rotation (FR-021).
- **Decision: moderation notices (PRD open question 2).** Notices to readers say "the moderators" rather than naming the host team. This keeps internal team names out of reader-facing text and avoids a choice that design partners split on; a host can change the wording later (FR-028).
- **Decision: feed backfill (PRD open question 3).** The feed check does not follow pagination links to backfill older articles on its first run; it imports only the entries the feed currently lists, up to the 100-entry limit. Backfill is deferred to a later version.
- **Decision: WordPress integration (PRD open question 4).** Whether the token snippet ships in the WordPress plugin or as a separate plugin is a decision for the WordPress plugin maintainers and is out of scope for this specification. The forum behaviour is the same either way.
- **Out of scope (v1), per the PRD:** reactions, likes and polls inside the embed; uploads in embedded comments; threaded replies in the embed; per-host themes beyond the existing class-name option; chat embeds.
- **Sign-in on the host site** is the host's responsibility. The forum trusts the host's signed token for the reader's identity and does not verify the host's session itself; hosts only issue tokens for readers whose email they have verified.
- **Email verification**: a forum account created from a reader token is treated as having a confirmed email, because the host verified it. Existing forum accounts are matched by email and are not changed in other ways.
- **Account matching** is by email only. Accounts are never merged or re-linked automatically when a host reader's email later changes.
- **Team model**: a host team is an existing forum group. Group owners manage membership with the group tools they already use; this specification adds no membership list of its own.
- **Moderation** by a host team uses the existing category moderation tools; no new moderation actions are introduced.
- **Comment cache**: a comment list may be up to one minute stale for other readers, as on today's embed; a reader's own new comment is shown to them immediately.
- **Intranet hosts** are only for forums that are self-hosted by the organisation running them; a hosted forum cannot reach private networks.
- **Staff action log** entries are the existing record-keeping mechanism; no new audit system is introduced.
- **Reporting and export** use the existing admin user-export columns, minus any email or IP columns.
- **Data protection**: the forum remains the controller for its members' data; host teams receive only the fields listed in FR-037.
- **Default limits** (token lifetime, feed interval, trust level for the comment box) are as listed in FR-039 and may be changed by admins.
- **Rollout**: the feature ships behind a single admin setting that is off by default. Existing embeddable hosts keep working unchanged until a team is named or commenting is turned on.
