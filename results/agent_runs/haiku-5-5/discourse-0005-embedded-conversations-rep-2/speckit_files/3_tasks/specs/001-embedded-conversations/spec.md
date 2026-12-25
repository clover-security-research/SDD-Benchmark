# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations` (feature directory name; this step does not create a git branch)

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments (PRD v1.2)"

## Context

Discourse embeds show a topic's replies under a host site's article (embedded comments). Today the embed is read-only: readers who want to join in leave the article for the forum, sign up or sign in, and find the topic again. Embedded Conversations lets readers who are already signed in on the host site read and comment under the article, lets each host's editorial team run its own host, and keeps members-only articles' comments members-only. The feature ships behind the site setting `embed_conversations_enabled` (off by default), in the "Embedding" area.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Signed-in host reader comments under an article (Priority: P1)

A reader who is signed in on the host site opens an article and sees the article's comments with a comment box beneath them. They write a comment and it appears in the list immediately, without leaving the page, opening a new tab, creating a second account, or answering a cookie prompt.

**Why this priority**: This is the core promise of the feature (PRD G1) and the main lever on the 3.1% reader-to-commenter conversion rate. Nothing else delivers value without it.

**Independent Test**: With commenting turned on for a host, load an article of that host with a valid reader token for a signed-in reader, submit a comment, and confirm the comment appears under the reader's name in the same page without any navigation or sign-up step.

**Acceptance Scenarios**:

1. **Given** a host with commenting on and a valid reader token for reader Ana, **When** Ana opens an article of that host, **Then** the comments are listed and a comment box shows "Commenting as <Ana's forum username>".
2. **Given** Ana is viewing the article, **When** she submits a comment, **Then** the comment appears in the list at the end of the conversation without a page reload, and the comment box is cleared.
3. **Given** a host with commenting off, **When** a signed-in reader opens an article, **Then** the comments are listed but no comment box is shown.
4. **Given** a host with commenting on and a reader token whose host does not match the article's host, **When** the reader tries to comment, **Then** the comment is refused and no post is created.
5. **Given** a reader whose token has expired, **When** they try to comment, **Then** the comment is refused with a message that asks them to sign in again on the host site, and any text they typed is kept in the box.
6. **Given** a reader who is not a member of any group that may create topics in the article's category, **When** they comment on an article of a host with commenting on, **Then** the comment is accepted (host readers do not need category create permission).
7. **Given** a visitor who is not signed in on the host site, **When** they open an article, **Then** they see the comments as today and a "Sign in to comment" button that opens the host's sign-in page (or the host's sign-in callback where one is provided).

---

### User Story 2 - One identity across the embed and the forum (Priority: P1)

A reader's first use of a reader token links them to a forum account. A reader who already has a forum account with the same email is linked to that account, so their comments show the same username, avatar, badges and trust level as on the forum. From the embed, the reader can open the full discussion already signed in as that account.

**Why this priority**: Without one identity, host readers get duplicate accounts (the "must not end up with a second account" concern from Fieldnote) and the trust-level rules that govern posting are wrong. It is required for US1 to be correct for returning members.

**Independent Test**: Create a forum account for an email address, then present a reader token with the same email for the first time. Confirm the comment is posted under the existing account and that "Open full discussion" lands the reader on the topic signed in as that account.

**Acceptance Scenarios**:

1. **Given** no forum account and no existing link for a reader, **When** the reader's token is used for the first time, **Then** a forum account is created with the token's name and email (treated as verified), a username suggested from the name, and the reader is linked to it.
2. **Given** a forum account with the token's email already exists and no link exists, **When** the token is used for the first time, **Then** the reader is linked to that existing account and the comments show that account's username, avatar and badges.
3. **Given** a reader is already linked, **When** a later token carries a changed name, email or avatar, **Then** the account's avatar follows the token's avatar, and the existing link is kept (the link is by the host's reader identifier, not by email).
4. **Given** a reader is signed in on the embed, **When** they choose "Open full discussion", **Then** a new tab opens on the topic and the reader is signed in on the forum as the same account without a cookie prompt.
5. **Given** a reader's token is valid but the linked account is suspended or inactive, **When** they try to comment, **Then** the comment is refused and the reader sees a message that the account cannot comment; the comments remain readable.
6. **Given** a reader token whose host reader identifier is already linked to one account, **When** a token for a different forum account's email would link a second account for the same host reader, **Then** the request is refused rather than silently changing the link.

---

### User Story 3 - Members-only articles keep members-only comments (Priority: P1)

An article whose topic lives in a read-restricted category shows its comments only to readers whose forum account can read that category. Everyone else sees the comment count and a "Members can join this conversation" teaser instead of the comments and the comment box.

**Why this priority**: Showing a restricted conversation to non-members is a privacy and contractual failure for publishers with subscriber content (Meridian Flow B). Hosts cannot launch commenting without it.

**Independent Test**: Put an article's topic in a category that only a group can read. Confirm a member sees the comments and comment box, and a non-member (and a visitor) sees only the count and the teaser, including after a cached page has been served to someone else.

**Acceptance Scenarios**:

1. **Given** an article whose topic is in a category readable only by group G, **When** a reader whose linked account is in G opens the article, **Then** the comments and comment box are shown.
2. **Given** the same article, **When** a visitor or a reader outside G opens it, **Then** only the comment count and the text "Members can join this conversation" are shown, and no comment text, usernames or avatars are shown.
3. **Given** a reader is added to or removed from G, **When** they next load an article, **Then** what they see reflects the new membership.
4. **Given** a restricted article's comments were loaded for a member moments earlier, **When** a visitor loads the same article, **Then** the visitor never receives the member-only comment list from any shared cache.
5. **Given** a public article whose topic is moved into a restricted category, **When** a visitor loads it, **Then** the restricted rules apply to the moved topic from the next load.

---

### User Story 4 - Host team runs its host without a forum admin (Priority: P2)

Admins create each embeddable host and name a host team (an ordinary group). Team members see their hosts under "Embedding" in their user menu and, on the host page, generate or rotate the sign-in key, turn commenting on or off, set the sign-in URL, choose the category new articles land in, and see feed status and download the commenter list. Group owners manage team membership the same way they manage any group.

**Why this priority**: Self-service for desks and agencies is the goal of the feature (G3) and what removes the forum-admin bottleneck (Meridian's 14 desks). It depends on US1 to be useful but can be verified separately.

**Independent Test**: As an admin, create a host and name a team. As a member of that team who is not staff, open the host page, rotate the key, toggle commenting, change the category, and confirm the changes take effect for readers without an admin's involvement.

**Acceptance Scenarios**:

1. **Given** an admin creates a host and names a group as its team, **When** a member of that group (not staff) opens the user menu, **Then** the host appears under "Embedding".
2. **Given** a team member opens the host page, **When** they click "Generate sign-in key", **Then** the key is shown once in full, and later views show only that a key exists.
3. **Given** a host with a current key K1, **When** a team member rotates it to K2, **Then** tokens signed with K2 are accepted immediately and tokens signed with K1 are still accepted for one hour, after which they are refused.
4. **Given** a team member changes the category, **When** they choose a category, **Then** only categories in which the team can create topics are offered, and new articles land there.
5. **Given** a user who is not a member of the team and not an admin, **When** they open the host page, **Then** they are refused and learn nothing about the host's key, feed or reader data.
6. **Given** a group owner adds someone to the team group, **When** that person next opens the user menu, **Then** their hosts appear, and removing them removes access without any admin action.
7. **Given** an admin names no team for a host, **When** the host is used, **Then** it keeps working as before and commenting stays off until a team member or admin turns it on.
8. **Given** a team member changes a setting, **When** the change is saved, **Then** the staff action log records the change with the fields changed; key generation and rotation are logged too.

---

### User Story 5 - New articles appear automatically from the article feed (Priority: P2)

When a host team sets an article feed (RSS 2.0, Atom 1.0 or sitemap XML), the forum checks it on a schedule and creates topics for new articles whose link belongs to the host, so comments are open as soon as an article is published. Changed articles update their topic's first post. The host page shows the result of the last check so the team can see what went wrong without asking an admin.

**Why this priority**: "New articles don't appear until someone visits" is a top-five embedding ticket (33). It is independently valuable even without comments, but it sits behind US4 because the team sets the feed.

**Independent Test**: Set a feed URL on a host, publish a new entry whose link matches the host, wait for one check interval, and confirm a topic exists for the article and the host page shows the check time, status and entry count.

**Acceptance Scenarios**:

1. **Given** a host with a feed URL, **When** a new entry whose link belongs to the host appears, **Then** a topic is created for it within one check interval (default 15 minutes).
2. **Given** an entry whose link does not belong to the host, **When** the feed is checked, **Then** no topic is created for it.
3. **Given** an entry already imported whose content changed, **When** the feed is checked, **Then** the topic's first post is updated and no duplicate topic is created.
4. **Given** a feed that cannot be fetched or parsed, **When** it is checked, **Then** the host page shows the time, the HTTP status (or the failure) and the first 2,000 characters of the response.
5. **Given** a feed larger than 5 MB or containing more than 100 new entries, **When** it is checked, **Then** the check stops at the limit, imports up to 100 new entries, and the host page says the feed was truncated.
6. **Given** a host with "Intranet host" enabled on a site where the site setting allows intranet hosts, **When** the feed points to an address on a private network, **Then** the feed is fetched and its articles imported.
7. **Given** a host without "Intranet host", **When** its feed points to a private-network or loopback address, **Then** the fetch is refused and the failure is shown on the host page.

---

### User Story 6 - Host team moderates comments under its articles (Priority: P2)

Host team members moderate the comments under their host's articles with the same tools a category moderator has: hide, delete, close, pin and unlist topics and posts, and handle flags in the review queue. A reader's flag on a comment shows up for the team without any forum moderator acting.

**Why this priority**: "Let our editors moderate their own comments" (58 tickets) is a stated need, but moderation only matters once readers can comment (US1), so it follows US1 and US4.

**Independent Test**: As a team member, flag a comment under an article of the host, confirm the flag appears in the review queue, then hide the comment and close the topic, all without forum staff involvement.

**Acceptance Scenarios**:

1. **Given** a reader flags a comment under an article in the team's category, **When** a team member opens the review queue, **Then** the flag is listed.
2. **Given** a team member hides a comment or closes a topic in the category, **When** readers next load the article, **Then** the change is visible to them.
3. **Given** a team member uses moderation tools on a topic outside the team's category, **When** they try, **Then** the action is refused.
4. **Given** a moderation action by a team member, **When** it is taken, **Then** it appears in the staff action log and review history like any category moderator's action.
5. **Given** a host is deleted or loses its team, **When** the change is saved, **Then** the team's moderation rights in that category are removed unless another host with the same team still uses the category.

---

### User Story 7 - Host reporting and commenter list (Priority: P3)

Host team members see comments per article and active commenters over the last 30 days on the host page, and can download a CSV of the commenters for a chosen period so desks can match commenters to their subscriber CRM. The CSV contains the same kind of columns as the admin user export plus comment count and last comment time, and never contains a member's email address or IP address.

**Why this priority**: Reporting helps desks run their hosts, and the export feeds a real CRM workflow, but neither blocks the core conversation or moderation flows. The privacy constraint on the export is mandatory when it ships.

**Independent Test**: Create comments from three readers in a chosen period, download the CSV, and confirm it has one row per commenter with comment count and last comment time, and no email or IP columns.

**Acceptance Scenarios**:

1. **Given** comments on a host's articles in the last 30 days, **When** a team member opens the host page, **Then** the page shows comments per article and the number of active commenters.
2. **Given** a chosen period, **When** a team member downloads the commenter list, **Then** the CSV has one row per reader who commented on the host's articles in that period, with `comments_count` and `last_commented_at`.
3. **Given** the commenter list is downloaded, **When** the file is inspected, **Then** it contains no email address and no IP address for any reader, and the download is recorded in the staff action log.
4. **Given** a reader who commented only on another host's articles, **When** the export is run, **Then** that reader does not appear.

---

### User Story 8 - Admin rollout and configuration (Priority: P3)

Admins turn the feature on with `embed_conversations_enabled`, set the reader-token maximum age, the feed check interval and the minimum trust level for the comment box, and see an admin notice on sites with embeddable hosts that points to the host team setting. Existing embeddable hosts keep working unchanged until a team is named.

**Why this priority**: Required for a safe rollout to beta and GA, but it is configuration around the core flows rather than a flow in itself.

**Independent Test**: With the feature off, confirm embeds behave exactly as today. Turn it on, confirm the settings are applied and the notice appears on a site with embeddable hosts, and confirm an existing host without a team is unchanged.

**Acceptance Scenarios**:

1. **Given** `embed_conversations_enabled` is off, **When** any embed loads, **Then** no comment box, sign-in token handling or host-team surface appears, and behaviour is unchanged from today.
2. **Given** a host without a team, **When** the feature is on, **Then** the host's embed works as before and commenting is off.
3. **Given** a site with embeddable hosts and the feature on, **When** an admin opens the admin dashboard, **Then** a notice points them to the host team setting.
4. **Given** an admin sets the reader-token maximum age above 168 hours or the feed check interval below 5 minutes, **When** they save, **Then** the value is rejected.

### Edge Cases

- A reader token is presented after its `exp`, or with `iat` more than the configured maximum age before `exp`: it is refused.
- A token signed with a key that was rotated out more than one hour ago: it is refused.
- A token whose `host` claim is for a different host than the article's host: it is refused for that article.
- A reader's linked forum account is deleted or anonymised: the link is cleared, and the next valid token creates or links a new account, without exposing any previous data.
- A host reader identifier is linked to one account and a token presents an email that belongs to a different existing account: the link is not changed (see User Story 2, scenario 6).
- A forum account is linked to two host reader identifiers on the same host: the second link is refused and the team is told why in the host page's activity view.
- Commenting is turned off while a reader is typing: the submit is refused with a message; typed text is kept.
- A reader's comment is held by spam checks or watched-words rules: it is not shown to others until staff or the team releases it, and the reader sees that it is awaiting review.
- Trust-level rate limits block a new reader from posting more: the reader sees the limit message; reading is unaffected.
- A reader edits or deletes their own embedded comment after the forum's edit window has passed: the same refusal as on the forum applies.
- A topic in a restricted category gets a new comment while a visitor's cached page is still valid: the visitor's view of restricted comments still shows only the teaser.
- A feed entry links to the host but its topic already exists under another article: no duplicate topic is created.
- A feed serves more than 100 new entries in one check: only the first 100 are imported, and the next check continues from where it stopped.
- A feed uses a redirect to a private-network address on a host not marked intranet: the redirect is refused.
- A team member is removed from the team group while viewing the host page: their next request is refused.
- The category of a host is changed while a team's moderation rights depend on it: rights move to the new category; the old category is cleaned up unless another host still uses it.
- A host is deleted while readers have active sessions: their sessions end at the token's expiry; new comments are refused immediately.
- Two hosts share one team and one category: removing one host does not remove the team's rights in that category while the other host still uses it.
- A reader on a site where the feature is off sends a token: the token is ignored and the embed behaves as a visitor.

## Requirements *(mandatory)*

### Functional Requirements

**Reader sign-in**

- **FR-001**: The embed MUST accept a reader token from the host page at load time. The token MUST be a signed token (HMAC-SHA256 JWT) signed with the host's current or previous sign-in key, and MUST carry the claims listed in the Reader Token section.
- **FR-002**: A reader token MUST be refused when it has expired, when its host does not match the embeddable host it is used with, when its signature does not verify with the current key or a previous key still within its one-hour grace period, or when its lifetime (`exp` minus `iat`) exceeds the configured maximum (default 24 hours, administrator-configurable up to 168 hours).
- **FR-003**: On first valid use, the forum MUST link the host's reader identifier (`host` + `sub`) to one forum account, and store the link. If an account with the token's email already exists, the link MUST be to that account; otherwise an account MUST be created using the token's name and email, treating the email as verified, with a username suggested from the name.
- **FR-004**: A host reader identifier MUST be linked to at most one forum account per host. A token that would link a second account to the same identifier MUST be refused and the refusal recorded for the team.
- **FR-005**: The reader's avatar MUST be taken from the token's avatar URL when the account is created and whenever the token presents a different avatar URL.
- **FR-006**: Readers who are not signed in on the host site MUST see the comments as visitors do today, with a "Sign in to comment" control that sends them to the host's sign-in URL or, where the embed provides one, calls the host's sign-in callback.
- **FR-007**: The embed MUST keep reader identity inside the embed session. A reader's embed session MUST NOT create or extend a forum login and MUST be accepted only for the embed's own comment endpoints.

**Comments**

- **FR-008**: A signed-in host reader MUST be able to comment on any article of a host whose commenting is on, regardless of their category create permission.
- **FR-009**: The comment box MUST appear only when the host has commenting on, the site has the feature on, and the reader is signed in and meets the comment box minimum trust level (default 0).
- **FR-010**: Comments MUST use Markdown and be subject to the post length, rate limit, spam and watched-words rules that apply to a post by the reader's trust level.
- **FR-011**: A comment MUST appear in the commenter's own view immediately after it is accepted, and the comment list MUST be refreshed from the server's response to the submission.
- **FR-012**: A reader MUST be able to edit or delete their own embedded comments under the same rules as on the forum.
- **FR-013**: Embedded comments MUST be shown in post order, with no nested replies, and no reactions, likes, polls or uploads are offered inside the embed.

**Members-only articles**

- **FR-014**: For an article whose topic is in a category the reader's linked account cannot read, the comments, usernames, avatars and comment text MUST NOT be shown. The embed MUST show only the comment count and the text "Members can join this conversation". The same rule applies to visitors.
- **FR-015**: Comment lists shown to a reader whose view depends on their account (or on the category they can read) MUST NOT be served from a cache shared with other viewers. Shared caching MAY be used only for the view a visitor sees, and that view MUST already reflect category restrictions.
- **FR-016**: Changes to a reader's category access MUST be reflected the next time they load an article.

**Host teams and host page**

- **FR-017**: An admin MUST be able to name one host team (a group) for each embeddable host, and to change or remove it. A host has at most one team; a group may be the team of several hosts.
- **FR-018**: Members of a host's team, and admins, MUST be able to see the host on the host page and in the user menu under "Embedding". No other user MAY see the host's sign-in key, feed status, feed excerpt, commenter list or reader data.
- **FR-019**: Host team members MUST be able to generate or rotate the sign-in key. The full key MUST be shown once at generation or rotation. Rotation MUST keep the previous key valid for exactly one hour.
- **FR-020**: Host team members MUST be able to turn commenting on or off, set the sign-in URL, set the article feed URL, mark the host as an intranet host (where the site setting allows it), and choose the category new articles go into from the categories the team can create topics in.
- **FR-021**: Team membership MUST be managed by owners of the team group using the existing group tools, with no admin action needed.
- **FR-022**: When a host is deleted or loses its team, the team's moderation rights in the host's category MUST be removed unless another host with the same team still uses that category.

**Moderation**

- **FR-023**: Host team members MUST be able to moderate topics and posts in the host's category with the same actions a category moderator has (review queue, flags, hide, delete, close, pin, unlist) and no action outside that category.
- **FR-024**: Moderation notices shown to readers MUST say "the moderators" and MUST NOT name the host team.
- **FR-025**: Moderation taken by host team members MUST be recorded in the staff action log and review history.

**Article feed**

- **FR-026**: When a feed URL is set, the forum MUST check it at the configured interval (default 15 minutes, minimum 5) and create topics for new entries whose link belongs to the host, using the existing host URL match. Entries whose link does not belong to the host MUST be ignored.
- **FR-027**: Feeds MAY be RSS 2.0, Atom 1.0 or sitemap XML (with last-modified dates). A feed larger than 5 MB MUST be refused; a check MUST import at most 100 new entries and MUST say so when it truncates.
- **FR-028**: Changed entries MUST update their existing topic's first post and MUST NOT create duplicate topics.
- **FR-029**: The host page MUST show, for the last feed check: the time, the result (HTTP status or failure), the number of entries, and the first 2,000 characters of the response.
- **FR-030**: Feed fetches and article imports for a host without "Intranet host" MUST refuse addresses on private, loopback and link-local networks, including after redirects. For a host marked "Intranet host" on a site where the admin has enabled intranet hosts, they MUST be allowed to reach private networks.

**Reporting and export**

- **FR-031**: The host page MUST show, for the last 30 days, comments per article and the number of active commenters.
- **FR-032**: Team members MUST be able to download a CSV of commenters for their host for a chosen period: one row per reader who commented on the host's articles in that period, with the admin user export's identity and activity columns plus `comments_count` and `last_commented_at`.
- **FR-033**: The commenter CSV and every host team view MUST NOT include any member's email address or IP address, and the host team MUST NOT be able to see them through moderation tools.
- **FR-034**: The download of the commenter list MUST be recorded in the staff action log.

**Admin, configuration and audit**

- **FR-035**: The feature MUST be off by default behind `embed_conversations_enabled`. When off, embeds and the forum MUST behave as they do today.
- **FR-036**: Admins MUST be able to set the reader-token maximum age (default 24 hours, maximum 168), the feed check interval (default 15 minutes, minimum 5), and the comment box minimum trust level (default 0).
- **FR-037**: Changes to a host's team, and key generation, rotation and setting changes, MUST be recorded in the staff action log with the fields changed. Key values MUST NOT be recorded in the log.
- **FR-038**: Existing embeddable hosts MUST keep working unchanged until a team is named; commenting MUST be off until a team member or admin turns it on.
- **FR-039**: Sites with embeddable hosts MUST see an admin notice pointing to the host team setting once the feature is on.

**Security and privacy**

- **FR-040**: Only the host reader identifier, the linked account's public profile (username, name, avatar, badges, trust level) and the content the reader wrote MAY be shown to host teams. Host teams MUST NOT receive a reader's email address or IP address through any surface.
- **FR-041**: Sign-in keys MUST be stored encrypted at rest and MUST NOT be shown again after the one-time display.
- **FR-042**: Comment, sign-in and feed endpoints MUST reject requests from a host whose feature is off, or whose commenting is off, with a clear reason.

### Key Entities

- **Embeddable host**: An article source (a desk's section, a blog, a course platform) with its embed settings. Carries its host team, category, sign-in key state, commenting state, sign-in URL, feed settings and last feed check result.
- **Host team**: An ordinary group that names the people who run one host. Membership is managed by the group's owners. Its members get host-page access and moderation rights in the host's category.
- **Reader token**: A short-lived signed statement from the host about one of its readers: the host, the reader's identifier on the host, verified email, optional name and avatar, issue and expiry times. It is verified with the host's sign-in key and never stored.
- **Host reader link**: The stored association of one host reader identifier with one forum account, per host. It is what makes a returning reader show up as the same account.
- **Embed session**: The short-lived, reader-scoped state that lets the embed show a reader's view and accept their comments for the token's lifetime. It is not a forum login.
- **Feed check result**: The last check's time, outcome, entry count and response excerpt for a host.
- **Commenter list**: The per-host, per-period summary of readers who commented, with counts and last comment time, without contact or network data.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On partner sites, the share of readers who click "Continue discussion" or otherwise start the embed's comment flow and go on to post rises from 3.1% to at least 8% within 90 days of GA.
- **SC-002**: A signed-in host reader can post a comment under an article in one step, from opening the article to seeing their comment in the list, without leaving the page, in under 30 seconds in usability sessions with at least 90% of participants completing it on the first attempt.
- **SC-003**: Support tickets tagged `embedding` for the five themes in the PRD (commenting in the embed, own login for comments, editor moderation, new articles not appearing, subscriber-only comments) fall by at least 50% in the two quarters after GA.
- **SC-004**: A comment page for an article on a front page renders in under 300 ms at the 95th percentile, and serving the front-page article adds no more than one forum render per minute for visitors.
- **SC-005**: In an audit of 100% of restricted-category test articles, a visitor or non-member never sees comment text, usernames or avatars, including when a member has just loaded the same article.
- **SC-006**: Desks on a multi-desk publisher can perform key rotation, category change, commenting changes and moderation without a forum admin, with zero forum-admin tickets for those tasks in a 30-day beta period.
- **SC-007**: Feed-based topic creation occurs within one check interval (15 minutes by default) of a new article being published on 95% of checks for correctly configured feeds.
- **SC-008**: 100% of commenter list exports and host-team views tested in the audit contain no email address or IP address.

## Assumptions

- **Open questions resolved (PRD §13)**:
  - *Key rotation and sessions*: rotating a sign-in key does not end existing reader sessions; they run until their token's expiry, as the PRD leaned. Only the new key is accepted for new tokens, and the previous key remains valid for one hour.
  - *Moderation notice wording*: readers see "the moderators", not the host team's name, since team names are internal and the design partners were split. This is revisitable without changing the rest of the feature.
  - *Feed backfill pagination*: the first feed run does not follow pagination links; backfill is deferred to a later release.
  - *WordPress plugin distribution*: out of scope for this feature. The reader-token format is specified here so that any integration (plugin, mu-plugin or custom code) can produce tokens; choosing the packaging is a separate decision.
- **Intranet hosts are gated by a site setting**: a host team member may tick "Intranet host" only when the site administrator has enabled intranet hosts (default off). The PRD has the host team tick it directly; this spec adds an admin gate because on a hosted site the option would let host teams make the forum fetch addresses inside its own network. Northwind's self-hosted instance enables it in the beta.
- **Commenter export columns**: the PRD asks for "the same columns as the admin user list export". That export includes email and IP address, which G5 forbids for host teams. The host export therefore uses the identity and activity columns of that export only, excluding email and IP. This overrides the PRD wording where they conflict.
- **Category moderation scope**: a host team's moderation rights apply to every topic in the host's category, as for any category moderator. If two hosts share a category, their teams can moderate each other's articles in it. Teams that need article-level separation should use separate categories.
- **Moderation rights do not widen read access**: host teams gain moderation rights only in their host's category. The planning step must confirm that granting those rights does not give a team read access to a restricted category it could not otherwise read.
- **Visitor caching**: visitors continue to receive the one-minute shared cache of the comment page; any view that depends on a reader's account or category access is not shared.
- **Reader accounts**: an account created from a token is a normal forum account, subject to the forum's standard trust and rate limits; email is treated as verified only because the host has verified it.
- **Account linking across hosts**: a forum account may be linked to one reader per host, so a single person with two host accounts on the same host is refused rather than merged.
- **Expired or anonymised accounts**: a reader whose linked account is deleted is re-linked on their next valid token, and no previous content is reattached.
- **Edit and delete windows**: an embedded comment's edit and delete rules are the forum's rules for the reader's trust level at the time of the action.
- **Language and localisation**: the embed's new strings are translatable and follow sentence case.
- **Feature flag**: the feature is off by default and only admins enable it; sites that never enable it see no change.
- **Reporting timeframes**: the "last 30 days" view uses the site's time zone; the commenter export uses a period chosen by the team with a maximum of one year per download.
- **Dependencies**: the host's own site must be able to sign readers in and produce signed tokens with its sign-in key; the existing embed script, existing embeddable host URL matching and the existing embed import are reused.
- **Out of scope (v1)**: reactions, likes and polls in the embed; uploads in embedded comments; threaded replies; per-host themes beyond the existing class name option; chat embeds.
