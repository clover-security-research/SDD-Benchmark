# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD v1.2 — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments. Readers signed in on a host site comment under articles without a second sign-up or cookie prompt; each embeddable host gets a host team that sets up, runs and moderates its own host; members-only articles keep members-only comments."

## Overview

Embedded comments are read-only today: a reader must click through to the forum, sign up or in, and find the topic again, and only 3.1% of those who click go on to post. This feature makes the embed the place where the conversation happens.

- A reader who is already signed in on the host site (newspaper, company blog, course platform) is recognised by the embed and can comment right under the article.
- Each embeddable host gets a **host team** (an ordinary group) that runs the host itself: sign-in key, article feed, destination category, commenting on/off, and moderation of the comments under its articles.
- Articles in read-restricted categories show their comments only to readers who can read that category.

The whole feature is behind the site setting `embed_conversations_enabled` (off by default). With it off, and for existing hosts until a team is named and commenting is turned on, embeds behave exactly as they do today.

## Terminology

- **Host**: an embeddable host (a site or section allowed to embed comments).
- **Host site**: the website that embeds the comments.
- **Host reader**: a person signed in on the host site whose page passes a **reader token** to the embed.
- **Reader token**: a short-lived signed assertion from the host site saying who the reader is (host, reader id on the host site, verified email, optional name and avatar, issue and expiry times).
- **Sign-in key**: the secret the host site uses to sign reader tokens, one current key per host.
- **Host team**: the group chosen by an admin to run a host.
- **Host page**: the page where a host team manages one host.
- **Article**: a topic created from a page of a host (the embedded topic).
- **Comment**: a reply on an article, as shown in the embed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A signed-in host reader comments under an article (Priority: P1)

Ana is signed in on a news site. She opens an article; the embedded comments show the existing comments and, below them, a comment box labelled "Commenting as ana_k". She already has a forum account with the same email, so her comment appears under that account with her avatar and badges. A reader with no forum account gets one created automatically. A reader who is not signed in on the host site sees the comments as a visitor and a **Sign in to comment** button that takes them to the host's sign-in page.

**Why this priority**: This is the core value: it removes the extra tab, second sign-up and cookie prompt, and is the behaviour behind the conversion goal. Nothing else in the feature matters without it.

**Independent Test**: With one host that has commenting on and a sign-in key, load an article with a valid reader token for (a) an email that matches an existing member, (b) an unknown email, and (c) no token. Post a comment in (a) and (b) and confirm authorship, immediate visibility, and the visitor experience in (c).

**Acceptance Scenarios**:

1. **Given** commenting is on for the host and a valid token whose email matches an existing member, **When** the article loads, **Then** the comment box appears showing that member's username and a comment posted from it is authored by that member (same username, avatar, badges, trust level as on the forum).
2. **Given** a valid token whose email matches no member, **When** the reader first loads the article, **Then** an account is created with the token's name and email (email treated as verified) and a username suggested from the name, and the reader is linked to it for all later visits.
3. **Given** a reader already linked to an account, **When** a later token carries a different reader name or email, **Then** the link and account stay the same.
4. **Given** the reader submits a comment, **When** the server accepts it, **Then** the comment list shown to that reader includes the new comment immediately, without a full reload and without waiting for any caching delay.
5. **Given** the reader is not signed in on the host site, **When** the article loads, **Then** they see the comments as a visitor does and a **Sign in to comment** button; the button goes to the host's configured sign-in page, or triggers the host page's own sign-in callback when one is provided.
6. **Given** the reader token is expired, malformed, signed with the wrong key, issued for a different host, or has a lifetime longer than the site allows, **When** it is presented, **Then** it is rejected, the reader is treated as a visitor, and nothing is created or linked.
7. **Given** the reader's account is suspended or silenced, or its trust level is below the site's minimum for the comment box, **When** the article loads or a comment is submitted, **Then** no comment is accepted and the reader is told why in plain language.
8. **Given** a reader's comment violates the same rate limits, length limits or spam/watched-words checks that apply to any post on the forum, **When** submitted, **Then** it is rejected or held exactly as a forum post would be.
9. **Given** the reader wrote a comment in the embed, **When** they edit or delete it, **Then** they can do so for as long as they could on the forum.

---

### User Story 2 - Members-only articles keep members-only comments (Priority: P1)

An investigation lives in a restricted category readable only by subscribers. A subscriber sees the 40 comments and the comment box; a visitor, or a signed-in reader whose account cannot read that category, sees "40 comments — Members can join this conversation" and no comment text.

**Why this priority**: Without this, the feature leaks restricted content to the public; it is a release blocker, not an enhancement.

**Independent Test**: Put an article in a restricted category; load it as a visitor, as a host reader whose account is in the allowed group, and as a host reader whose account is not; verify who sees comment text, then change group membership and reload.

**Acceptance Scenarios**:

1. **Given** an article in a read-restricted category, **When** a reader whose account can read the category loads it, **Then** they see all comments and the comment box (if commenting is on).
2. **Given** the same article, **When** a visitor or a host reader whose account cannot read the category loads it, **Then** they see only the comment count and the teaser, with no comment text, authors, or excerpts.
3. **Given** a reader is added to or removed from an allowed group, **When** they next load an article, **Then** what they see reflects the change at that load (not up to a minute or any cache period later).
4. **Given** a front-page article is under heavy load, **When** different audiences (visitors, members, non-members) request the same article, **Then** no audience is ever served another audience's view.
5. **Given** a host reader whose account cannot read the article's category, **When** they try to post a comment to it directly, **Then** the request is refused.

---

### User Story 3 - A host team sets up and runs its own host (Priority: P2)

Tom owns the `culture-desk` group, which an admin named as the team of the Culture host. Tom opens **Embedding** in his user menu, opens his host's page, generates a sign-in key (shown once) and copies it into the CMS, turns on **Commenting**, sets the sign-in URL and the section's feed URL, and later switches new articles to a new category — all without an admin.

**Why this priority**: It removes the admin bottleneck (58 + 33 + 71 tickets) and is the precondition for scaling to publishers with many hosts. It depends on Story 1 to be useful but is separately testable.

**Independent Test**: As an admin create a host and name a group as its team; as a non-staff team member perform every host-page action; as a non-member confirm none of it is available.

**Acceptance Scenarios**:

1. **Given** a user is a member of a host's team group, **When** they open the user menu, **Then** an **Embedding** entry lists exactly the hosts their team(s) run, and each opens its host page. Users who are on no team do not see the entry.
2. **Given** a team member on the host page, **When** they generate a sign-in key, **Then** the key is displayed exactly once and cannot be viewed again afterwards.
3. **Given** a host that already has a key, **When** a team member rotates it, **Then** a new key becomes current, the previous key keeps validating tokens for 1 hour, and after that hour tokens signed with it are rejected.
4. **Given** a team member toggles Commenting, sets the sign-in URL, sets the feed URL, or picks a category, **When** they save, **Then** the change takes effect for readers and for new articles, and invalid values (for example a non-web URL) are rejected with a clear message.
5. **Given** the category picker, **When** a team member opens it, **Then** it offers only categories in which the team can create topics.
6. **Given** a user who is not on the host's team and is not an admin, **When** they request the host page or any of its actions, **Then** access is denied and the host's existence and settings are not disclosed.
7. **Given** a host with no team (all existing hosts at launch), **When** the feature is enabled, **Then** the host works exactly as before and only an admin can change it.
8. **Given** an admin edits or creates a host in Admin > Embedding, **When** they choose a team, **Then** they can pick any one group; one group may be the team of several hosts; a host has at most one team.
9. **Given** a team member is removed from the team group (or the group is deleted), **When** they next act, **Then** they immediately lose host-page and moderation access.

---

### User Story 4 - Open full discussion continues on the forum, signed in (Priority: P2)

From the embed, Ana clicks **Open full discussion**. The topic opens in a new tab on the forum and she is already signed in as the same account, so she can react, like, vote in polls, upload, and read threads.

**Why this priority**: The embed deliberately excludes reactions, polls and uploads, so this is the bridge to them. It is secondary to commenting itself.

**Independent Test**: With a valid token for a linked ordinary member, trigger **Open full discussion** and confirm the new tab lands on the topic signed in as that member; repeat for staff, suspended and two-factor accounts and confirm the safeguards.

**Acceptance Scenarios**:

1. **Given** a host reader linked to an ordinary active account, **When** they click **Open full discussion**, **Then** the forum opens on the topic in a new tab, signed in as that account.
2. **Given** the linked account is a staff member (admin or moderator), is suspended, or has second-factor authentication enabled, **When** the reader clicks **Open full discussion**, **Then** no forum session is created from the token; the topic opens as for a visitor, and the reader signs in on the forum normally.
3. **Given** the token is invalid or expired, **When** the reader clicks the button, **Then** no session is created.
4. **Given** the reader's embed identity, **When** they use the embed, **Then** no forum login is established until they explicitly choose **Open full discussion**.

---

### User Story 5 - Host team moderates comments under its own articles (Priority: P2)

A reader flags a comment under a Culture article. The flag appears in the review queue of the Culture desk members, who hide the comment and close the topic. Forum moderators need do nothing.

**Why this priority**: Desks owning moderation is a design-partner condition, but it only matters after commenting exists.

**Independent Test**: As a non-staff team member, handle a flag, hide, delete, close, pin and unlist on an article of the host; then confirm the same actions are refused on a topic that is not one of the host's articles, including topics in the same category.

**Acceptance Scenarios**:

1. **Given** a flag on a comment under a host's article, **When** a team member opens the review queue, **Then** they see it and can resolve it.
2. **Given** a team member viewing a host article or its comments, **When** they use hide, delete, close, pin or unlist, **Then** the action works and appears in the staff action log and review history like any category moderator's action.
3. **Given** a topic in the same category that is not one of the team's host's articles (for example another host's article, or an ordinary forum discussion), **When** a team member tries to moderate it or sees its flags, **Then** they have no such rights, unless they already hold them for another reason.
4. **Given** a host's destination category changes, **When** the change is saved, **Then** the team's moderation rights follow the host's articles; they are removed from the old category's content unless another host of the same team still uses it.
5. **Given** a host is deleted or loses its team, **When** that happens, **Then** the former team's moderation rights over its articles end, except where another host of the same team still uses the same category.
6. **Given** a team member works in the review queue, host page or moderated topics, **When** they view readers, **Then** they see username, name and avatar only — never email address or IP address.

---

### User Story 6 - New articles get their topics automatically from a feed (Priority: P2)

The Culture desk pastes its section's feed (RSS, Atom or sitemap). Within the polling interval of an article being published, its topic exists and is open for comments, with no one needing to visit it first. Changed entries update the topic's first post. The host page shows when the feed was last checked, the HTTP status, the entry count and the beginning of the response, so the desk can diagnose "our feed isn't picked up" alone.

**Why this priority**: Removes the "new articles don't appear until someone visits" tickets (33) and a design-partner requirement (Northwind), but commenting works without it.

**Independent Test**: Point a host at a feed with new and changed entries (some from other domains); after one polling cycle verify topics, updates, rejections, and the status panel; then break the feed and verify the status shows the failure.

**Acceptance Scenarios**:

1. **Given** a feed URL is set, **When** the polling interval elapses (default 15 minutes, minimum 5), **Then** the feed is checked and a topic is created for each new entry whose link belongs to the host.
2. **Given** a feed entry whose link does not belong to the host, **When** the feed is checked, **Then** it is ignored.
3. **Given** a changed entry, **When** the feed is checked, **Then** the existing topic's first post is updated the way the existing embed import does.
4. **Given** a feed larger than 5 MB or with more than 100 new entries, **When** checked, **Then** the oversized feed is rejected with a visible status, and at most 100 new entries are processed per check (the rest on later checks); the feed is never followed backwards through pagination to backfill older articles.
5. **Given** a check completes (successfully or not), **When** the team opens the host page, **Then** it shows the time, HTTP status, number of entries, and the first 2,000 characters of the response.
6. **Given** the feed URL points to a site other than the host, or to a private/internal address when the host is not an intranet host, **When** it is saved or checked, **Then** it is refused.
7. **Given** RSS 2.0, Atom 1.0, and a `sitemap.xml` with `lastmod`, **When** each is used as the feed, **Then** all three are understood.

---

### User Story 7 - Intranet host (Priority: P3)

Northwind's forum runs inside its network and its engineering blog is reachable only from the intranet. An **Intranet host** can have its feed read and its articles and images imported from the private network, so topics appear within 15 minutes and employees comment with their intranet SSO token.

**Why this priority**: Required by one design partner but affects a narrow set of sites; it also carries the largest security risk in the feature, so it is gated tightly.

**Independent Test**: With one host marked Intranet and one not, point both at a feed on a private address; verify only the intranet host works, and that the intranet host cannot reach addresses other than its own host name.

**Acceptance Scenarios**:

1. **Given** a host marked Intranet whose feed and articles resolve to private addresses, **When** the feed is polled, **Then** the feed, articles and their images are fetched.
2. **Given** a host not marked Intranet, **When** its feed or article points to a private address, **Then** the fetch is refused as it is today.
3. **Given** an Intranet host, **When** a feed entry, redirect or image points to a private address on a different host name than the host's own, **Then** it is refused.
4. **Given** a host team member who is not an admin, **When** they look at the Intranet setting, **Then** they can see its state but cannot change it; only an admin can enable it.

---

### User Story 8 - Host reporting and commenter list (Priority: P3)

The host page shows comments per article and the number of active commenters over the last 30 days, plus a per-host dashboard (comments, commenters, readers signed in, share of readers who continued on the forum). Team members can download a CSV of the readers who commented in a chosen period so desks can match them to their subscriber CRM.

**Why this priority**: Valuable for adoption and for the success metrics, but not needed for the core loop.

**Independent Test**: Post comments from several readers across two periods; verify the counts and the CSV contents and that the CSV contains no email or IP.

**Acceptance Scenarios**:

1. **Given** comments exist on a host's articles, **When** a team member opens the host page, **Then** they see comments per article and active commenters for the last 30 days.
2. **Given** a team member requests the commenter list for a period, **When** the file is produced, **Then** it has one row per reader who commented on the host's articles in that period, with public profile fields (username, name, avatar), the reader's id on the host site, `comments_count` and `last_commented_at`, and **no email address, IP address or other private member data**.
3. **Given** the commenter list is downloaded, **When** it completes, **Then** the download is recorded in the staff action log with who, which host, and the period.
4. **Given** a non-team member, **When** they request the report or the file, **Then** access is denied.

---

### Edge Cases

- The feature setting is off: embeds, feeds, host pages and sign-in behave as before; reader tokens are ignored; no host page or user-menu entry appears.
- A token's `host` does not match the host that owns the article, or the article does not belong to the token's host: rejected, no comment created.
- A comment is submitted for a topic that is not an article of any host, is closed, archived, deleted or not visible to the reader: refused.
- Commenting is turned off for a host between page load and submit: the submit is refused with a clear message.
- Two hosts' readers share an email address: they link to the same forum account (one identity); two different readers on the same host with the same email also resolve to that one account.
- The token's email matches an account that is staff, suspended, or not activated; or a different reader id on the same host later presents an email already linked to another reader: no silent takeover — see Requirements for the rule.
- A token's email domain is rejected by the site's allowed/blocked email domain rules, or the suggested username is taken or invalid: a valid unique username is derived; a blocked domain is rejected with no account created.
- The reader's `avatar_url` is unreachable, huge, not an image, or points to a private address: sign-in and commenting still succeed; the avatar is skipped.
- A linked forum account is deleted: the stale link is discarded and the next token creates a new link/account.
- A burst of invalid tokens or comment attempts from one source: throttled; valid readers unaffected.
- Rotating a key: sessions already established keep working until their token expiry; tokens signed with the previous key stop working one hour after rotation.
- A host's category is a restricted category the team cannot read or create in: it cannot be chosen.
- A single group is the team of several hosts and one of them is deleted: moderation rights stay for the hosts that remain.
- A request comes from a page on a domain that is not the host's: the embed refuses sign-in and comment actions.
- The feed times out, returns an error, malformed XML, or an entry whose article cannot be fetched: the status panel shows it; other entries and later checks are unaffected.

## Requirements *(mandatory)*

### Functional Requirements

**Reader sign-in**

- **FR-001**: A host site MUST be able to sign a reader in to the embed by passing a reader token signed with the host's current sign-in key.
- **FR-002**: A reader token MUST carry the host, the reader's id on the host site, a verified email, issue time and expiry time, and MAY carry a display name and avatar URL. A token MUST be rejected if any required claim is missing, it is expired, its issue time is in the future, its lifetime exceeds `embed_reader_token_max_age_hours` (default 24, maximum 168), its signature does not match the host's current key or (within the grace period) previous key, or its host claim does not match the host identified by the page the embed is on.
- **FR-003**: On first use of a token, the system MUST link the pair (host, reader id) to a forum account and remember the link: to the existing account whose email matches the token's email, otherwise to a newly created account with the token's name, the token's email treated as confirmed, and a username suggested from the name. Later tokens for the same pair MUST resolve to the same account regardless of changes to name or email in the token.
- **FR-004**: Automatic linking to an existing account and creation of a forum session MUST NOT apply to staff accounts (admins, moderators). A token matching a staff account's email MUST be treated as a visitor with no comment box. Suspended accounts MUST NOT comment or be signed in.
- **FR-005**: New accounts created from tokens MUST honour the site's email domain allow/block rules and username rules, and be created at the lowest trust level.
- **FR-006**: The reader's avatar MUST be taken from the token's avatar URL when an account is created through the host and when that URL changes, unless the reader has since chosen an avatar on the forum. An existing member's chosen avatar MUST NOT be overwritten at first link. Avatar retrieval MUST use the same outbound-request safeguards as other user-supplied URLs and MUST never block sign-in.
- **FR-007**: Readers without a valid token MUST see the embed as visitors do, plus a **Sign in to comment** button that goes to the host's sign-in URL; where the host page supplies its own sign-in callback, that MUST be used instead.
- **FR-008**: An embed-only identity MUST NOT create a forum login, and MUST be accepted only by the embed's own actions.
- **FR-009**: **Open full discussion** MUST open the topic on the forum in a new tab signed in as the linked account, subject to FR-004 and to the following: it MUST NOT create a session for accounts with second-factor authentication enabled, and MUST require a currently valid token.
- **FR-010**: Invalid-token attempts and sign-in/comment attempts MUST be rate limited per source and per host without affecting valid readers.

**Comments**

- **FR-011**: When commenting is on for the host, the reader's account may comment, and the account meets `embed_comment_box_min_trust_level` (default 0), the embed MUST show a comment box labelled with the account's username. Otherwise no comment box appears.
- **FR-012**: Comments MUST use the forum's Markdown, and the same length limits, rate limits, spam checks, watched-word rules, and silenced/suspended restrictions as a post by that account on the forum. Uploads are not available in the embed.
- **FR-013**: A host reader MUST be able to comment on any article of a host with commenting on, without needing permission to create posts in the article's category on the forum — but only on articles of the token's host, that are open (not closed, archived or deleted), and that the reader's account can read (FR-016).
- **FR-014**: A submitted comment MUST name the article the embed is showing, and the system MUST verify the article belongs to the token's host. The refreshed comment list MUST be returned in the same response so it redraws without a second round trip.
- **FR-015**: A reader MUST be able to edit and delete their own embedded comments for as long as they could on the forum.

**Members-only articles**

- **FR-016**: For an article in a read-restricted category, comment text, authors and excerpts MUST be shown only to readers whose linked account can read that category; everyone else MUST see only the comment count and the "Members can join this conversation" teaser.
- **FR-017**: Changes to a reader's access (group added/removed) MUST apply at that reader's next article load.
- **FR-018**: Performance caching MUST NOT cause one audience's view to be shown to another. Views containing restricted comment text MUST never be served from any cache shared between readers; public articles MAY be served from a shared cache that expires in no more than one minute.

**Host teams**

- **FR-019**: In Admin > Embedding, an admin MUST be able to name, change and clear a host team (a group) for each host. A host has at most one team; a group may be the team of several hosts. Automatic groups (such as everyone or trust-level groups) and groups that anyone can join on their own MUST NOT be selectable as a team.
- **FR-020**: Members of a host's team group (and admins) MUST see the host under **Embedding** in the user menu and be able to open its host page. All other users MUST receive no access and no information about the host.
- **FR-021**: On the host page, team members MUST be able to: generate or rotate the sign-in key; turn Commenting on or off; set the sign-in URL; set the article feed URL; choose the category new articles go into (from categories where the team can create topics); see feed status; see reporting; and download the commenter list. Only an admin may change the **Intranet host** setting (FR-031).
- **FR-022**: The sign-in key MUST be shown exactly once at generation or rotation, stored so that it cannot be read back, and never appear in logs, the staff action log, or any page afterwards. Rotation MUST keep the previous key valid for 1 hour and then retire it. A team member or admin MUST be able to retire the previous key immediately.
- **FR-023**: Rotating a key MUST NOT end already established embed identities before their token expiry.
- **FR-024**: Admins MUST retain every host capability (including creating and deleting hosts and naming teams); team members MUST NOT be able to create or delete hosts, name or change teams, or change site settings.

**Moderation by host teams**

- **FR-025**: Host team members MUST be able to hide, delete, close, pin and unlist the host's articles and their comments, and to see and handle flags on them in the review queue, using the same tools category moderators have.
- **FR-026**: The team's moderation reach MUST be limited to the articles of its own host(s). A team MUST NOT gain moderation rights, flags, or visibility over other topics in the same category (other hosts' articles with other teams, ordinary discussions) merely because the category is shared. If the existing category-moderation mechanism cannot be scoped this way, the team's category choice MUST be limited so that no such exposure arises.
- **FR-027**: Team moderation rights MUST follow the host: they move with the host's category, and are removed when the host is deleted or loses its team, unless another host of the same team still justifies them.
- **FR-028**: Moderation actions by team members MUST appear in the staff action log and review history like those of any category moderator. Reader-facing moderation notices MUST refer to "the moderators", not the team's name.

**Privacy**

- **FR-029**: Host team members MUST NOT receive any member's email address or IP address through any host-team surface: host page, reporting, commenter list, review queue content for readers, or logs. They see comments and public profile (username, name, avatar) only. Host sites receive from the forum only what they already supplied.

**Article feed**

- **FR-030**: When a feed URL is set, the system MUST check it every `embed_feed_poll_minutes` (default 15, minimum 5), and create topics for new entries whose link belongs to the host under the existing host URL match, and update changed entries as the existing embed import does. Feeds up to 5 MB and at most 100 new entries per check are processed. The feed URL MUST be on the host's own domain; feed checks and article imports MUST use the same outbound-request protections as other fetches of user-supplied URLs, including for each redirect.
- **FR-031**: An admin MAY mark a host as an **Intranet host**, in which case feed checks, article imports and their images MAY reach private network addresses of the host's own domain only. All other hosts keep today's protections. Redirects or resources pointing at private addresses of any other name MUST be refused.
- **FR-032**: After each check the system MUST store and show on the host page the time, HTTP status, number of entries, and the first 2,000 characters of the response (visible only to the host's team and admins).

**Reporting**

- **FR-033**: The host page MUST show comments per article and active commenters over the last 30 days, and a per-host dashboard of comments, commenters, readers signed in, and the share of readers who continued on the forum.
- **FR-034**: Team members MUST be able to download a CSV of the readers who commented on the host's articles in a chosen period, one row per reader, with username, name, avatar, the reader's id on the host site, `comments_count` and `last_commented_at`, and no private member data (FR-029).

**Logging and configuration**

- **FR-035**: The staff action log MUST record: host team changes (admin), sign-in key rotation, host setting changes with the changed fields (team member or admin), and commenter list downloads. Entries MUST NOT include key material.
- **FR-036**: The settings `embed_conversations_enabled` (default off), `embed_reader_token_max_age_hours` (default 24, maximum 168), `embed_feed_poll_minutes` (default 15, minimum 5) and `embed_comment_box_min_trust_level` (default 0) MUST be admin-only and documented.
- **FR-037**: Existing hosts MUST keep working unchanged until an admin names a team; commenting MUST be off for every host until a team member or admin turns it on. At general availability, admins of sites with hosts MUST see a notice pointing to the host-team setting.
- **FR-038**: Documentation with sample code for producing reader tokens in Node, PHP and Python MUST be published.

### Key Entities

- **Embeddable host**: a host allowed to embed comments. Gains a team, a sign-in key and its previous key (with expiry), a commenting switch, a sign-in URL, a feed URL, an intranet flag, and the latest feed check result (time, status, entry count, response excerpt). Keeps its destination category.
- **Host team**: an ordinary group; zero or one per host; may serve several hosts.
- **Reader link**: remembers that reader id X on host H is forum account U; unique per (host, reader id).
- **Embed identity**: the short-lived, embed-only recognition of a reader, lasting as long as their token and not a forum login.
- **Reader token**: the signed assertion supplied by the host site.
- **Article / comment**: the embedded topic and replies already modelled by the forum.
- **Feed check result**: the stored outcome of the last poll for a host.
- **Commenter list**: a period report of readers who commented on a host's articles, public fields only.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A host reader can post a comment from the embed in a single step, with no new tab, second sign-up or cookie prompt (0 prompts in Safari, Firefox and Chrome default settings).
- **SC-002**: On design-partner sites, at least 8% of readers who view an article with comments go on to comment (reader-to-commenter conversion), up from 3.1% today.
- **SC-003**: Embedding support tickets fall by 50% within two quarters of general availability.
- **SC-004**: 95% of comment pages render in under 300 ms, and a front-page article peaking at 40,000 views per minute causes no more than one full render of its public page per minute.
- **SC-005**: A new feed entry has a topic open for comments within one polling interval (15 minutes by default) in 99% of cases.
- **SC-006**: In acceptance testing, 0 comment texts of a restricted-category article are visible to visitors or to readers without category access, including under cache and load tests.
- **SC-007**: In acceptance testing, 0 email addresses or IP addresses appear in any host-team surface (host page, report, CSV, review queue content for readers).
- **SC-008**: A host team can complete setup (key, commenting, sign-in URL, feed, category) in under 10 minutes without an admin; every one of the four design partners' hosts is set up that way during beta.
- **SC-009**: A reader who already has a forum account ends up with exactly one account in 100% of tested sign-ins, including across several hosts.
- **SC-010**: A team member can handle a flagged embedded comment (hide it and close the topic) with no forum-staff involvement in 100% of tested cases, and has no rights over any topic that is not their host's article.

## Assumptions

- **Q1 (key rotation vs. sessions)**: Rotation does not end established embed identities; they run to their token expiry (the PRD's leaning, wanted by Meridian). The previous key stops working after 1 hour, and a team member can retire it immediately if a key is leaked.
- **Q2 (moderation notices)**: Reader-facing notices say "the moderators", not the team's name, to avoid exposing team identities and to keep wording consistent with the forum.
- **Q3 (feed backfill)**: Feeds are not paginated or backfilled on first run; this is deferred to a later version.
- **Q4 (WordPress token snippet)**: Shipping the snippet in the WP Discourse plugin vs. a separate package is a distribution decision outside this specification; this spec covers the forum side and the published sample code (FR-038).
- **PRD conflict — commenter list columns**: The PRD asks for "the same columns as the admin user list export", which include email and IP, while goal G5 and the data-controller condition forbid sharing them. G5 takes precedence; the list contains public profile fields, the host-site reader id (which the host itself supplied) and the two comment fields.
- **PRD conflict — Intranet host**: The PRD lets team members tick **Intranet host**, but that setting lets the forum reach the private network. It is admin-only and limited to the host's own domain; team members see its state. Flow E is still met because the admin enables it once.
- **PRD conflict — category-wide moderation**: The PRD's mechanism gives the team moderation of the whole destination category. Because categories can be shared between hosts or with ordinary discussions (for example one Members category), this spec requires moderation to be limited to the host's own articles (FR-026); how is a planning decision.
- **PRD conflict — token lifetime**: The reader token table says "≤ 24 h" while the setting maximum is 168 hours. The site setting is authoritative; 24 hours is its default.
- **PRD gap — account takeover protection**: Because a key holder can claim any email, linking and forum sessions exclude staff accounts, and sessions exclude two-factor accounts and suspended accounts (FR-004, FR-009). Staff can still comment on the forum normally; host readers whose email matches a staff account only see the visitor view in the embed.
- **PRD gap — flagging**: Flow D's reader flag is raised on the forum (via **Open full discussion**); flagging inside the embed is not in v1.
- **PRD gap — team group choice**: Automatic groups and groups open to self-join cannot be teams (FR-019), since joining them would otherwise grant host control.
- **Sign-up restrictions**: Hosts vouch for their readers, so invite-only and manual-approval sign-up rules do not block automatic account creation; email domain and username rules still apply.
- **Scope**: Reactions, likes, polls, uploads, threaded replies in the embed, per-host themes beyond the existing class name parameter, and chat embeds are out of scope for v1.
- **Dependencies**: Builds on existing embeddable hosts, topic import from embedded pages, groups and category moderation, review queue, staff action log, avatar handling, site settings and the user menu.
- **Rollout**: Beta on 15 Feb 2027 with the four design partners (hosted and the self-hosted Northwind); general availability on 29 Mar 2027 in the 3.7 release.
