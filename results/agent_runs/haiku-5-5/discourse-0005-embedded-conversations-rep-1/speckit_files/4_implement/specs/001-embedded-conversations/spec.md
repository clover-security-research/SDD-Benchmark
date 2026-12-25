# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations` (directory name; no branch was created by this step)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments (PRD v1.2, approved for build)."

**Ships behind**: `embed_conversations_enabled` (off by default), area "Embedding"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Signed-in host readers comment under an article (Priority: P1)

A reader who is already signed in on a publisher's or company's site (the host site) reads an article and sees the article's comments with a comment box beneath them. They write a comment and it appears straight away under their forum identity, with no new tab, no second sign-up and no third-party cookie prompt. Visitors who are not signed in on the host site keep reading the comments and get a "Sign in to comment" button that takes them to the host's sign-in page.

**Why this priority**: This is the core outcome of the feature (G1). Today only 3.1% of readers who open the discussion go on to post, against 9–14% on competing widgets. Without in-embed commenting, nothing else in this feature matters.

**Independent Test**: With commenting turned on for a host, sign in as a host reader on the host site, open an article, post a comment, and confirm it appears immediately under that reader's forum account. Separately, open the same article signed out and confirm the comment box is replaced by a "Sign in to comment" button.

**Acceptance Scenarios**:

1. **Given** commenting is on for a host and a reader is signed in on the host site, **When** they open an article of that host, **Then** a comment box appears under the comments showing the forum username they will comment as.
2. **Given** a host reader has written a comment, **When** they submit it, **Then** the comment appears in the comment list at once, without a page reload or a new tab, and is attributed to their forum account.
3. **Given** a host reader is not in the groups that may create topics in the article's category, **When** they comment on an article of that category, **Then** the comment is accepted (host readers are not limited by the category's create permissions).
4. **Given** a visitor who is not signed in on the host site, **When** they open an article, **Then** they see the comments and a "Sign in to comment" button that opens the host's sign-in page, and no comment box.
5. **Given** commenting is off for the host, **When** a signed-in host reader opens an article, **Then** they see the comments but no comment box.
6. **Given** a host reader has posted a comment, **When** they edit or delete it within the same window they would have on the forum, **Then** the change is applied in the embed and the list is refreshed.
7. **Given** a reader's sign-in token has expired, **When** they try to comment, **Then** they are shown the visitor view with the "Sign in to comment" button and their draft is not lost.

---

### User Story 2 - One identity across the embed and the forum (Priority: P1)

A host reader who already has a forum account (matched by email, or linked on an earlier visit) comments as that same account, with the same username, avatar, badges and trust level. A reader who has no forum account gets one created from the details the host supplies. Using **Open full discussion** takes the reader to the topic on the forum already signed in as that account.

**Why this priority**: Fieldnote's learners must not end up with a second account (Appendix A), and the identity split is the most common objection to in-embed commenting. It is required for the core flow to be trustworthy.

**Independent Test**: Create a forum account with email X. Sign in on the host as a reader with email X, comment in the embed, and confirm the comment is posted under the existing account. Then use **Open full discussion** and confirm the forum opens signed in as that account.

**Acceptance Scenarios**:

1. **Given** a forum account exists with the same email as a host reader's details, **When** that reader first comments in the embed, **Then** the comment is posted under the existing account and that account is remembered as linked to the reader on that host.
2. **Given** no forum account matches a host reader's email, **When** the reader first comments, **Then** a new account is created using the name supplied by the host and a username suggested from that name, and the account's email is treated as confirmed.
3. **Given** a reader has a linked account on a host, **When** they return on a later visit, **Then** they are recognised as the same account with no duplicate created, even if the host later changes the reader's display name.
4. **Given** a host supplies an avatar address for a reader, **When** the account is created or the avatar address changes, **Then** the reader's avatar is updated to match.
5. **Given** a signed-in host reader clicks **Open full discussion**, **When** the forum opens in a new tab, **Then** the reader is already signed in as the linked account on arrival, without a cookie prompt.
6. **Given** the linked account is suspended or otherwise cannot sign in on the forum, **When** the reader tries to comment or continue to the forum, **Then** they are refused with a clear message and no comment is created.

---

### User Story 3 - A host team runs its own host (Priority: P1)

An admin creates an embeddable host and names a host team (an ordinary forum group). From then on, members of that team, without involving forum admins, can generate and rotate the host's sign-in key, turn commenting on or off, set the sign-in address used by the "Sign in to comment" button, set the article feed, mark a host as an intranet host, choose the category new articles land in, and see the status of the feed. Group owners add and remove team members the same way they do for any group.

**Why this priority**: Meridian Press has 14 desks and every key, category move or question goes through two forum admins. Self-service is the stated goal G3 and the main reason the design partners want this.

**Independent Test**: As an admin, create a host and name a group as its team. As a member of that group who is not staff, open the host page from the user menu and change each setting; confirm the changes take effect, and confirm a non-member cannot open the host page.

**Acceptance Scenarios**:

1. **Given** an admin has named a team for a host, **When** a team member opens **Embedding** in their user menu, **Then** they see that host and can open its host page.
2. **Given** a team member is on the host page, **When** they generate a sign-in key, **Then** the key is shown once in full, and a later visit shows only that a key exists.
3. **Given** a sign-in key is in use, **When** a team member rotates it, **Then** the new key is active immediately and the previous key stays valid for 1 hour so the host's systems can be updated.
4. **Given** a team member turns commenting on, **When** a signed-in host reader next opens an article of that host, **Then** the comment box is shown.
5. **Given** a team member picks a category, **When** new articles are imported afterwards, **Then** their topics land in that category, and only categories the team member can create topics in are offered.
6. **Given** a user who is not a member of the team (and not an admin), **When** they try to open the host page or change any of its settings, **Then** access is refused.
7. **Given** a group owner adds someone to the team group, **When** that person next opens the user menu, **Then** the host appears for them, with no admin involvement.
8. **Given** an admin changes the team on a host, **When** the change is saved, **Then** the former team loses host page access and moderation rights for that host's category, and the new team gains them.

---

### User Story 4 - The host team moderates its comments (Priority: P1)

Members of a host team handle the comments under their host's articles with the usual moderation tools: hide, delete, close, pin and unlist topics, and handle flags in the review queue. A reader's flag on a comment under a Culture article reaches the Culture desk's review queue, not only the forum's moderators.

**Why this priority**: "Let our editors moderate their own comments" is the third most common embedding ticket (58) and a precondition for publishers to open commenting at all.

**Independent Test**: Named team member flags a comment under an article of the host. Confirm the flag appears in the review queue for the team member, and that they can hide the comment and close the topic. Confirm a member of an unrelated team cannot see or act on it.

**Acceptance Scenarios**:

1. **Given** a reader flags a comment under an article of a host, **When** the flag is raised, **Then** it appears in the review queue for the host team's members.
2. **Given** a host team member hides a comment, **When** the change is saved, **Then** the comment is hidden for readers and the action is recorded in the staff action log.
3. **Given** a host team member closes a topic, **When** a reader tries to comment on it, **Then** the comment is refused.
4. **Given** a host team member is not staff and not a moderator elsewhere, **When** they use the moderation tools on topics in the host's category, **Then** the tools work, but only for topics in that category.
5. **Given** an admin or forum moderator acts on the same comment, **When** the action is taken, **Then** it is recorded the same way as any moderator action today.

---

### User Story 5 - Members-only articles keep members-only comments (Priority: P2)

When an article's topic sits in a category that only some groups can read, its comments are shown only to readers whose forum account can read that category. Everyone else sees the comment count and the teaser "Members can join this conversation". A reader who is later added to or removed from the category's groups sees the change the next time they load an article.

**Why this priority**: It is a condition of the Meridian subscriber-only use case (G4) and a support ticket theme (27 tickets), but it can be delivered after the basic commenting flow.

**Independent Test**: Put an article's topic in a category readable only by group G. A signed-in member of G sees the comments and can comment; a visitor and a host reader outside G see only the count and the teaser. Add the outside reader to G and confirm they see the comments on the next load.

**Acceptance Scenarios**:

1. **Given** an article's topic is in a category that a reader cannot read, **When** the reader opens the article, **Then** they see the number of comments and the teaser, and no comment text, usernames or comment boxes.
2. **Given** a reader can read the category, **When** they open the article, **Then** they see all comments as they would on the forum.
3. **Given** a reader is added to the category's groups, **When** they next load an article in that category, **Then** they see the comments.
4. **Given** a reader is removed from those groups, **When** they next load an article, **Then** they no longer see the comments, even if they loaded the same article earlier.
5. **Given** a comment page for a restricted article has been shown to someone who can read it, **When** an unauthorised reader or visitor loads the same article, **Then** they never receive the comment text from that earlier response.

---

### User Story 6 - New articles appear on the forum automatically (Priority: P2)

When a host sets an article feed (RSS, Atom or sitemap), the forum checks it about every 15 minutes and creates a topic for each new article whose link belongs to the host, so commenting is open as soon as the article is published. Changed articles update the topic's first post. The host page shows the result of the last check so a team can see what went wrong without asking an admin.

**Why this priority**: "New articles don't appear until someone visits" (33 tickets) and Northwind's core ask. It is independent of the commenting flow and can ship after it.

**Independent Test**: Set a feed on a host, publish a new entry with a link on that host, and confirm a topic appears within 15 minutes. Break the feed (for example, an unreachable address) and confirm the host page shows the failure time, HTTP status and the start of the response.

**Acceptance Scenarios**:

1. **Given** a host has a feed URL, **When** a new article with a link on that host is published, **Then** a topic for it exists within 15 minutes.
2. **Given** a feed entry links to a domain that is not the host's, **When** the feed is checked, **Then** no topic is created for that entry.
3. **Given** a previously imported article's title or body changed in the feed, **When** the feed is checked, **Then** the topic's first post is updated.
4. **Given** the last feed check failed, **When** a team member opens the host page, **Then** they see the time of the check, the HTTP status, the number of entries found, and the first 2,000 characters of the response.
5. **Given** a feed is larger than 5 MB or contains more than 100 new entries, **When** it is checked, **Then** the check stops at the limit, the host page says so, and the remaining entries are picked up on later checks.
6. **Given** a host is marked as an intranet host and its feed and articles are on a private network, **When** the feed is checked, **Then** the forum can reach them and import the articles; for every other host the normal address restrictions apply.

---

### User Story 7 - Host teams see their readers and activity without their contact details (Priority: P3)

Host team members see comments per article and the number of active commenters over the last 30 days on the host page. They can download a CSV list of readers who commented on the host's articles in a chosen period, with the username, name, avatar link and comment statistics, so the desk can match commenters to its subscriber CRM. The list never includes email addresses or IP addresses.

**Why this priority**: Reporting and export matter to desks, but they do not block commenting, and the privacy constraint (G5) must be designed in from the start.

**Independent Test**: Generate comments from three readers in a 30-day window. Confirm the host page counts match, download the commenter CSV, and confirm it has one row per reader, the agreed columns, and no email or IP column.

**Acceptance Scenarios**:

1. **Given** readers have commented on a host's articles, **When** a team member opens the host page, **Then** they see comments per article and the number of distinct active commenters for the last 30 days.
2. **Given** a team member chooses a period, **When** they download the commenter list, **Then** the CSV has one row per reader who commented in that period, with username, name, avatar link, comment count and last comment time.
3. **Given** the commenter list is downloaded, **When** the file is inspected, **Then** no email address or IP address appears in it or in any other host-page view.
4. **Given** a team member downloads the commenter list, **When** the download happens, **Then** the download is recorded in the staff action log.

---

### Edge Cases

- A reader's sign-in token was signed with the previous key after a rotation: it is accepted only during the 1-hour window after rotation; after that it is refused, and the reader's embed session already in progress continues until the token expires (see Assumptions).
- A token has an expiry further away than the configured maximum lifetime, or an issued-at time in the future: the token is refused.
- A host reader's email changes on the host site but the host's reader identifier stays the same: the reader stays linked to the same forum account (linking is by host and reader identifier, not by email after the first link).
- Two different hosts link the same forum account to readers with the same email: allowed; the account is shared.
- A host reader's chosen username conflicts with an existing username: a free username is suggested and the reader can change it on the forum.
- A host is deleted while its readers have open sessions: their embed sessions end at token expiry and they can no longer comment there.
- A host's team group is deleted or emptied: the host keeps working for readers, but no one can manage it until an admin names a new team, and moderation rights are removed from the category.
- A category is shared by two hosts with different teams: moderation rights for the category are held by both teams (see Assumptions).
- An article's category is changed on the forum after the topic exists: comment visibility follows the new category at the next load.
- A feed returns an error, times out, redirects to an address that is not allowed, or returns an unparseable document: the failure is recorded on the host page and the feed is retried at the next scheduled check.
- A feed entry has no date or a date in the future: it is handled as a new entry the first time it is seen.
- A comment is posted on a topic that has been deleted or hidden between page load and submission: the reader is told, and no comment is created.
- The reader's forum account is suspended, silenced or has reached a rate limit: the rules that apply on the forum apply in the embed, and the reader sees the same message.
- A signed-in host reader tries to comment in a restricted category they cannot read: the comment is refused, because the reader cannot see the topic.
- Commenting is turned off while a reader is typing: the submission is refused and the reader keeps their text.

## Requirements *(mandatory)*

### Functional Requirements

**Reader sign-in** (PRD §6.1)

- **FR-001**: A host site MUST be able to sign readers in to the embed by providing a reader token alongside the embed. A token MUST be signed with the host's current or previous sign-in key using a standard HMAC-SHA256 signed token format, and MUST carry the claims listed in the Reader Token entity description.
- **FR-002**: The forum MUST refuse a reader token whose expiry is later than its issued-at time plus the configured maximum lifetime (`embed_reader_token_max_age_hours`, default 24, maximum 168), whose issued-at time is in the future, whose signature does not verify, or whose host claim does not match the embedded host.
- **FR-003**: On first use of a valid token, the forum MUST link the host and reader identifier to a forum account: the existing account with the token's email if one exists, otherwise a newly created account using the token's name, a suggested username derived from that name, and the token's email treated as confirmed.
- **FR-004**: Once a reader is linked, the link MUST be used for all later visits to that host, regardless of changes to the reader's email or name on the host site.
- **FR-005**: The reader's avatar MUST be taken from the token's avatar address when the account is created and whenever that address changes.
- **FR-006**: Readers who are not signed in on the host site MUST see the comments as visitors do today, plus a "Sign in to comment" button that opens the host's sign-in address. If the host has supplied an `onSignInRequested` callback, the button MUST call it instead of navigating.
- **FR-007**: The reader's embed session MUST NOT create or extend a forum login. It MUST be accepted only for embed actions, and MUST end when the token expires.

**Commenting** (PRD §6.2)

- **FR-008**: When commenting is on for a host and the reader is signed in, a comment box MUST appear under the comments, naming the forum account the reader will comment as.
- **FR-009**: Comments MUST be written in Markdown and MUST follow the length and rate limits that apply to the reader's trust level on the forum. Spam and watched-word checks MUST run as they do on the forum.
- **FR-010**: A signed-in host reader MUST be able to comment on any article of a host with commenting on, regardless of whether their account may create topics in the article's category, provided they can read that category (see FR-016).
- **FR-011**: A comment MUST appear in the commenter's list immediately after submission, from the response to the submission, and the list MUST be refreshed from the server's response.
- **FR-012**: A reader MUST be able to edit or delete their own embedded comments for as long as they could on the forum.
- **FR-013**: Comments MUST be shown in post order. Nested (threaded) replies, reactions, likes, polls and uploads are out of scope for v1.

**Continuing on the forum**

- **FR-014**: **Open full discussion** MUST open the topic on the forum in a new tab with the reader already signed in as their linked account, without requiring a cookie prompt or a second sign-in.
- **FR-015**: A reader whose linked account cannot sign in to the forum MUST be refused on continue and on comment, with the same message the forum gives in that situation.

**Members-only articles** (PRD §6.3)

- **FR-016**: For an article whose topic is in a category the reader cannot read, the embed MUST show only the comment count and the teaser "Members can join this conversation". No comment text, usernames, avatars or comment boxes may be shown.
- **FR-017**: Visibility MUST be decided per reader at each load, so changes to group membership take effect on the next load of an article.
- **FR-018**: A cached comment response MUST NOT be served to a reader whose access differs from that of the reader for whom it was generated. Comment pages for restricted topics MUST NOT expose comment text through shared caching.

**Host teams and host page** (PRD §6.4)

- **FR-019**: An admin MUST be able to name one host team (a forum group) for each embeddable host, change it later, and remove it. A host has at most one team; a team may serve several hosts.
- **FR-020**: Members of a host's team MUST see that host under **Embedding** in the user menu and MUST be able to open the host page. No other user, except admins, may open the host page or change its settings.
- **FR-021**: On the host page, a team member MUST be able to:
  - generate a sign-in key (shown once in full) and rotate it, with the previous key remaining valid for 1 hour after rotation;
  - turn commenting on or off;
  - set the sign-in address used by the "Sign in to comment" button;
  - set the article feed address and mark the host as an intranet host (subject to FR-026);
  - choose the category new articles are imported into, from the categories the team can create topics in;
  - see the feed status (FR-030) and download the commenter list (FR-035).
- **FR-022**: Group owners of the team group MUST be able to add and remove its members through the usual group management, with no admin action.
- **FR-023**: Changing a host's team, category or deletion MUST update moderation rights on the host's category: the team MUST gain rights when named, and MUST lose them when removed, when the host is deleted, or when the host's category changes. Rights held through another host that still uses the same category and team MUST be kept.

**Moderation** (PRD §6.4, §7.4)

- **FR-024**: Host team members MUST be able to use the usual moderation tools on topics in the host's category: hide, delete, close, pin and unlist, handle flags in the review queue, and use the post admin menu.
- **FR-025**: Every moderation action taken by a host team member MUST appear in the staff action log and review history, like a category moderator's action.

**Article feed and intranet hosts** (PRD §6.5)

- **FR-026**: The forum MUST allow a host to be marked as an intranet host only where an admin has enabled intranet hosts site-wide (a new site setting, `embed_intranet_hosts_enabled`, off by default). Where that is not enabled, the intranet option is shown to the team as unavailable with an explanation.
- **FR-027**: When a feed address is set, the forum MUST check the feed about every `embed_feed_poll_minutes` (default 15, minimum 5) and create topics for new entries whose link is accepted for that host by the existing embeddable-host address rule.
- **FR-028**: For an existing topic whose article changed in the feed, the topic's first post MUST be updated as the existing embed import does.
- **FR-029**: The forum MUST accept RSS 2.0, Atom 1.0 and sitemap XML (with last-modified dates) feeds of up to 5 MB, creating at most 100 new entries per check.
- **FR-030**: After each check, the host page MUST show the time of the check, the HTTP status, the number of entries, and the first 2,000 characters of the response.
- **FR-031**: For an intranet host, the feed and its articles MUST be reachable on the host's private network. For all other hosts, the normal address restrictions MUST continue to apply to the feed and to each address it leads to.

**Reporting and privacy** (PRD §6.6, G5)

- **FR-032**: The host page MUST show, for the last 30 days, the number of comments per article and the number of distinct active commenters.
- **FR-033**: Host team members MUST be able to view the readers' public profile details (username, name, avatar) and comment content for their host's articles.
- **FR-034**: Host team members MUST never be shown or given a reader's email address or IP address, in the host page, in exports, or in any other view.
- **FR-035**: Host team members MUST be able to download the commenter list as CSV for a chosen period: one row per reader who commented on the host's articles in that period, with the public profile columns, `comments_count` and `last_commented_at`.
- **FR-036**: Each commenter list download MUST be recorded in the staff action log.

**Rollout and settings**

- **FR-037**: The feature MUST be off by default and MUST be enabled by the `embed_conversations_enabled` site setting. When off, the embed behaves exactly as it does today, and no feed checks run.
- **FR-038**: Existing embeddable hosts MUST keep working unchanged until an admin names a team. Commenting MUST stay off until a team member or admin turns it on.
- **FR-039**: `embed_comment_box_min_trust_level` (default 0) MUST control the minimum trust level for the comment box. Readers below it see the visitor view with a note that they need a higher trust level.
- **FR-040**: Sites with embeddable hosts MUST see an admin notice pointing to the host team setting when the feature reaches general availability.

**Audit**

- **FR-041**: Changes to a host's team MUST be recorded in the staff action log, as MUST key rotations and changes to host settings (with the names of the changed fields). The changed values of settings that hold secrets MUST NOT be recorded.

### Key Entities

- **Embeddable host**: An embedded comment source identified by its host address (for example `culture.meridianpress.example`). Holds its category, its team, its sign-in key(s), whether commenting is on, the sign-in address, its article feed settings and the result of the last feed check, and whether it is an intranet host.
- **Host team**: An ordinary forum group named by an admin for one or more hosts. Its members run the host page and moderate the host's comments. Its membership is managed by the group's owners.
- **Sign-in key**: A secret shared between the host site and the forum, used to sign reader tokens. Current and previous keys are held for a rotation window of 1 hour.
- **Reader token**: A signed statement from the host about one reader. Claims: `host` (required), `sub` (required, the reader's identifier on the host site), `email` (required, verified by the host), `name` (optional), `avatar_url` (optional), `iat` and `exp` (required, expiry at most the configured maximum after issue).
- **Host reader link**: The stored association between a reader's identifier on one host and one forum account. Unique per host and reader identifier; created on first use of a valid token and never changed by later email changes.
- **Embed reader session**: The temporary state that lets a host reader comment and continue to the forum from inside the embed for the life of their token. It is not a forum login.
- **Feed check record**: The result of the most recent feed check for a host: time, HTTP status, entry count and the first 2,000 characters of the response.
- **Commenter list**: A period-based report of the readers who commented on a host's articles. Its contents are limited to public profile details and comment statistics.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On partner sites, the share of readers who go on to post after opening the discussion rises from 3.1% to at least 8% within 90 days of general availability.
- **SC-002**: A signed-in host reader can post a comment under an article in one step (no new tab, no second sign-up, no cookie prompt), and the comment appears to them within 2 seconds of submitting it, in 95% of attempts.
- **SC-003**: Support tickets tagged `embedding` on the five themes covered by this feature (commenting in the embed, own login, editor moderation, new-article timing, subscriber-only comments) fall by at least 50% within two quarters of general availability.
- **SC-004**: The comment page for an article loads in under 300 ms for 95% of requests, including for readers who are signed in.
- **SC-005**: A front-page article receiving 40,000 views per minute causes no more than one full comment rendering per minute, and no measurable increase in forum load compared with the current embed.
- **SC-006**: In a test of every restricted article against readers inside and outside the category, 100% of readers outside it see only the count and the teaser, including readers who load the page shortly after a reader inside the category.
- **SC-007**: A host team can complete the first-time setup of a host (sign-in key, commenting on, feed set, category chosen) without any forum admin involvement, in under 15 minutes, in a usability check with partner teams.
- **SC-008**: New articles on a host with a feed have an open comment topic within 15 minutes of publication in 95% of cases.
- **SC-009**: In a privacy review of the host page, the commenter list and the moderation views, zero email addresses or IP addresses are visible to host team members.
- **SC-010**: Sites that have not enabled the feature see no change in the embed, and no feed checks are run for them.

## Assumptions

The following decisions were made without a human to ask. Each is a reasonable default taken from the PRD (or from the open questions in its §13) and should be reviewed by the reviewer named in the PRD.

- **Sign-in key rotation (PRD §13 Q1)**: Rotating a key does not end existing reader sessions; they run until their token expires. Decided in line with the PRD's lean, because the design partner rotates monthly and does not want readers signed out.
- **Moderation notice wording (PRD §13 Q2)**: Notices shown to readers say "the moderators" and do not name the host team. The team name stays visible to staff and team members. Chosen because the design partners disagree and the generic wording discloses less about who runs a desk.
- **Feed backfill (PRD §13 Q3)**: The first feed run imports only the entries the feed currently lists; following pagination links to backfill older articles is out of scope for v1.
- **WordPress plugin (PRD §13 Q4)**: The token snippets and the WP Discourse checkbox are a separate delivery in a different repository. This specification defines only the token contract that those snippets must follow. Where the snippets live is not decided here.
- **Commenter list columns (conflict resolved)**: The PRD asks for "the same columns as the admin user list export", but that export includes email addresses, which contradicts G5 and FR-034. The commenter list therefore contains only the public profile columns plus `comments_count` and `last_commented_at`.
- **Intranet hosts (security decision, flagged for review)**: Letting a host team bypass the normal address restrictions on its own is a server-side request risk, because a team member could point a feed at internal services. This specification makes the intranet option available only when an admin has enabled intranet hosts site-wide (FR-026), which keeps Northwind's flow intact while keeping the choice with admins. Reviewers should confirm this before planning.
- **Moderation scope (flagged for review)**: The PRD grants host teams moderation through their host's category. That means a team also moderates every topic in that category, including topics from other hosts or manually created topics. The spec keeps the PRD's approach (FR-024) because it is what the design partners asked for, but when several hosts share a category, all of their teams hold rights over it (see FR-023).
- **Reader linking**: A valid token is trusted to name a real reader with a verified email, as the PRD states. Matching by email to an existing account is therefore treated as a link to that person's account. The forum does not ask the reader to confirm this link.
- **Linking is by identifier, not email**: After the first link, a reader's identifier on the host is the key. Email changes on the host do not re-link or create a new account.
- **Reader trust and limits**: The comment length, Markdown and rate limits that apply to a reader are the ones that apply to their trust level on the forum. No separate limits are introduced for the embed.
- **Create-permission bypass**: Host readers can comment in a category without having permission to create topics there, but only when they can read the category. Read restriction is never bypassed.
- **Feature flag scope**: All new behaviour, including feed checks, is off until `embed_conversations_enabled` is turned on. Turning it off stops feed checks and hides the comment box, but does not delete team or key data.
- **Existing embeds**: Existing read-only embeds, the `class_name` option and the existing `discourseEmbedUrl` option behave as today.
- **Out of scope for v1**: reactions, likes and polls in the embed; uploads in embedded comments; threaded replies; per-host themes beyond `class_name`; chat embeds; backfilling older articles from feeds.
- **Admin user list**: Admins keep their existing user list export unchanged; only the host team's commenter list is restricted.
- **Technical choices are deferred**: How the token is verified, where embed sessions are stored, how comment pages are cached and how feeds are fetched are left to the planning step. The requirements above state only the outcomes and limits they must meet.
