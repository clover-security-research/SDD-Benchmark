# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD v1.2 — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments. Readers signed in on a host site comment under the article without a cookie prompt; each embeddable host gets a host team that runs and moderates its own host; members-only articles keep members-only comments."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A signed-in host reader comments under the article (Priority: P1)

A reader who is signed in on the host site (the newspaper, company blog or course platform) opens an article. The host's page hands the embed a signed proof of who the reader is. The embed recognises the reader, shows the comments and a comment box labelled with the account the reader is commenting as. The reader posts a comment and sees it appear immediately. If the reader already has a forum account with the same email, the comment appears under that account (same username, avatar, badges, trust level); otherwise an account is created for them. No new tab, no second sign-up and no cookie prompt are involved.

**Why this priority**: This is the core value of the feature and the most-requested change (96 + 71 support tickets). Everything else supports or protects it.

**Independent Test**: With commenting turned on for a host that has a sign-in key, load an embedded article with a valid reader token for a reader who has an existing forum account, post a comment, and confirm it appears at once under that account. Repeat with a token for a new reader and confirm one account is created and reused on the next visit.

**Acceptance Scenarios**:

1. **Given** commenting is on for the host and the reader holds a valid token whose email matches an existing, ordinary forum account, **When** the embed loads, **Then** the comment box says "Commenting as" that account's username and a posted comment appears immediately under that account.
2. **Given** a valid token for a reader with no forum account, **When** the embed first loads, **Then** exactly one account is created from the token's name and email (email treated as confirmed, username suggested from the name), and later visits with the same host reader id reuse it, even if the token's email or name later changes.
3. **Given** the token carries an avatar image and the account is created or the image address changes, **When** the embed loads, **Then** the account's avatar is updated to that image.
4. **Given** the reader is signed in on the host site and clicks **Open full discussion**, **When** the forum opens in a new tab, **Then** the reader is already signed in as the same account.
5. **Given** a reader is not signed in on the host site (no token), **When** the embed loads, **Then** they see the comments as a visitor and a **Sign in to comment** button that goes to the host's sign-in page (or, on single-page sites, triggers the site's own sign-in callback).
6. **Given** commenting is off for the host, **When** a signed-in reader loads the embed, **Then** no comment box appears and a comment submitted directly is rejected.
7. **Given** a reader comments, **When** they edit or delete their own comment, **Then** they can do so within the same time limits as on the forum.
8. **Given** the reader's trust level is below the site's minimum trust level for the comment box, **When** the embed loads, **Then** no comment box is shown to them.

---

### User Story 2 - Members-only articles keep members-only comments (Priority: P1)

An article whose topic lives in a read-restricted category shows its comments only to readers whose forum account may read that category. Everyone else sees the comment count and a "Members can join this conversation" teaser. Membership changes take effect the next time the reader loads an article.

**Why this priority**: Without it, enabling reader sign-in would either leak subscriber content or force publishers to avoid the feature on paid content (27 tickets). It is a privacy requirement, not an enhancement.

**Independent Test**: Put an article's topic in a category readable only by one group; load it as a member of that group, a non-member host reader and a visitor; confirm only the member sees comments, the others see count and teaser. Remove the member from the group and reload.

**Acceptance Scenarios**:

1. **Given** a topic in a restricted category with 40 comments, **When** a group member loads the embed, **Then** they see the 40 comments and the comment box.
2. **Given** the same topic, **When** a visitor or a non-member loads it, **Then** they see "40 comments" and the teaser, and none of the comment text, author names or avatars.
3. **Given** a reader is removed from (or added to) the category's group, **When** they load an article next, **Then** what they see reflects the change.
4. **Given** a member recently loaded the page, **When** a visitor loads the same article afterwards, **Then** the visitor never receives the member's view (comment content is never shared across readers with different access).
5. **Given** a host reader who is not a member of the restricted category, **When** they attempt to post to that article's topic, **Then** the post is rejected (commenting right does not extend to topics the reader cannot read).

---

### User Story 3 - A host team sets up and runs its own host (Priority: P2)

An admin creates an embeddable host as today and names a **host team** (an ordinary group). Members of that group see the host under **Embedding** in the user menu and, on the host page, can generate or rotate the sign-in key (shown once; previous key stays valid for 1 hour after rotation), turn commenting on or off, set the sign-in URL, set the article feed URL, choose the category for new articles (only from categories the team can create topics in), and see feed status. Group owners manage team membership as for any group. Admins can do everything a team can.

**Why this priority**: It removes the admin bottleneck (Meridian: 14 desks, two admins) and is needed for the agency use case (Brightline). It depends on the reader-token flow existing to be valuable.

**Independent Test**: As an admin, name a group as a host's team. As a non-staff member of that group, open the host page, generate a key, enable commenting and change the category; as a non-member, confirm the host page is unavailable.

**Acceptance Scenarios**:

1. **Given** a host with a team, **When** a team member opens **Embedding** in the user menu, **Then** they see exactly the hosts their groups are the team of (and nothing for other hosts).
2. **Given** a team member clicks **Generate sign-in key**, **When** the key is generated, **Then** it is displayed once and cannot be viewed again; rotating it keeps the previous key accepted for 1 hour and then rejected.
3. **Given** a team member changes commenting, sign-in URL, feed URL or category, **When** they save, **Then** the change takes effect and is recorded in the staff action log with the changed fields and the actor.
4. **Given** a team member picks a category, **When** the choices are shown, **Then** only categories the team can create topics in are offered, and a category outside that list is rejected on save.
5. **Given** a non-member (including a regular user, a moderator of another host, or a visitor), **When** they request a host page or any of its actions, **Then** access is denied.
6. **Given** an existing host with no team, **When** the feature is enabled, **Then** it behaves exactly as before and commenting stays off until a team or admin turns it on.
7. **Given** a team lead is a group owner, **When** they add or remove members, **Then** access to the host page follows immediately, with no admin involvement.

---

### User Story 4 - The team moderates comments under its articles (Priority: P2)

Host team members can hide, delete, close, pin and unlist topics and comments under their host's articles, and flags on those comments appear in the review queue for the team, not only for forum moderators. When a host's category changes, the team's moderation rights move with it. When a host is deleted or loses its team, those rights are removed unless another host with the same team still uses that category.

**Why this priority**: Required for "hosts run themselves" (58 tickets) and the agency scenario, but the embed can ship to a first partner before it.

**Independent Test**: Flag a comment under a host's article; confirm a team member sees it in the review queue and can hide it and close the topic, and that a non-team member who is not staff cannot. Change the host category and confirm rights follow.

**Acceptance Scenarios**:

1. **Given** a flagged comment on a host's article, **When** a team member opens the review queue, **Then** they see the flag and can act on it, and the action appears in the staff action log and review history.
2. **Given** the host category changes from A to B, **When** the change is saved, **Then** the team can moderate B and no longer A (unless another host with the same team uses A).
3. **Given** a host is deleted or its team is removed or replaced, **When** the change is saved, **Then** the old team's moderation rights over that category end unless another host with that same team still uses it.
4. **Given** team members moderate, **When** reader-facing moderation notices are shown, **Then** they refer to "the moderators", not the team's name.
5. **Given** a team member, **When** they use moderation tools, **Then** their reach is limited to the host's category and does not include member email or IP addresses.

---

### User Story 5 - New articles get topics from a feed (Priority: P2)

A host team sets an article feed (RSS, Atom or sitemap). On a schedule the forum checks the feed and creates topics for new entries whose link belongs to the host, and updates the first post of changed entries as the existing embed import does. The host page shows the last check: time, HTTP status, number of entries and the first 2,000 characters of the response. A host marked **Intranet host** can have its feed and articles fetched from a private network.

**Why this priority**: Fixes "new articles don't appear until someone visits" (33 tickets) and unblocks Northwind, but readers can comment on articles that already have topics without it.

**Independent Test**: Point a host at a feed with three new entries and wait one poll interval; confirm three topics exist in the host's category. Break the feed and confirm the host page shows the status and excerpt.

**Acceptance Scenarios**:

1. **Given** a feed URL is set, **When** the poll interval elapses, **Then** each new entry whose link is allowed for the host gets a topic, at most 100 new entries per check, and feeds over 5 MB are rejected with a visible status.
2. **Given** an entry changed since the last check, **When** the feed is next polled, **Then** the topic's first post is updated.
3. **Given** an entry whose link does not belong to the host, **When** the feed is polled, **Then** it is ignored.
4. **Given** the feed returns an error, **When** the team opens the host page, **Then** they see the time, status, entry count and excerpt of the response.
5. **Given** an Intranet host approved by an admin whose feed and articles resolve to a private address, **When** the feed is polled, **Then** the feed and articles are fetched and topics created within one poll interval.
6. **Given** a host that is not an intranet host, **When** its feed or an article link resolves to a private or internal address, **Then** the fetch is refused and the refusal shows in the feed status.
7. **Given** the feed is for a host, **When** a team member sets a feed URL on another domain than the host's, **Then** the save is rejected.

---

### User Story 6 - Host reporting and commenter list (Priority: P3)

The host page shows comments per article and active commenters over the last 30 days. Team members can download a CSV commenter list for a chosen period so desks can match commenters to their subscriber records. The list identifies each commenter by public profile information and the host's own reader id, never by email or IP address.

**Why this priority**: Useful for success measurement and desk workflows, but nothing else depends on it.

**Independent Test**: Post comments from several readers across articles, open the host page and confirm counts; download the CSV and confirm columns and the absence of email and IP data.

**Acceptance Scenarios**:

1. **Given** comments in the last 30 days, **When** a team member opens the host page, **Then** comments per article and the active commenter count match the data.
2. **Given** a chosen period, **When** a team member downloads the commenter list, **Then** there is one row per reader who commented on the host's articles in that period, with username, name, avatar, the host's reader id, comments count and last commented time.
3. **Given** the downloaded file, **When** inspected, **Then** it contains no email addresses, no IP addresses and no other non-public member data.
4. **Given** a download, **When** it completes, **Then** it is recorded in the staff action log.

---

### Edge Cases

- **Email takeover**: A token's email matches a forum account that is staff (admin or moderator), suspended or silenced → the token must not link to it or give it a session; the reader sees the embed as a visitor with an explanatory message. A host key holder must never be able to act as, or sign in as, a more privileged person by choosing an email.
- **Wrong host or topic**: A token for host A cannot post to, or read restricted content on, a topic embedded for host B or a topic that is not an embedded article; closed or archived topics reject comments.
- **Token problems**: Expired token, `exp` further than the configured maximum from `iat`, bad signature, unknown host, missing required field, signed with a key that was rotated more than an hour ago → treated as not signed in, with no account created.
- **Replay or leakage**: A reader token is only accepted by embed endpoints and never grants a forum login on its own; **Open full discussion** is the only way it becomes a forum session.
- **Host reader id reused with a new email**: The link by host + reader id wins; no second account is created.
- **Email already used by another link**: Two different host reader ids with the same email resolve to the same account without creating duplicates.
- **Username clashes or empty names**: A unique valid username is always produced.
- **Avatar address unreachable or pointing at an internal address**: The comment still works; the avatar is not fetched.
- **Rate limits and spam checks**: Reader comments are subject to the same limits, spam and watched-word checks as any post, and are rejected with a readable message.
- **Key rotation**: Existing reader sessions run to their expiry; the old key works for 1 hour only.
- **Cache**: A shared one-minute cache keeps front-page articles cheap, but no cached response is ever served to a reader with different access than the one it was built for.
- **Feature flag off**: All new behaviour is absent; embedding works exactly as it does today.
- **Deleted category, group or host**: Host page and moderation sync degrade gracefully and never leave stale moderation rights.
- **Concurrent first use**: Two simultaneous first requests for the same new reader create one account and one link.
- **Large feeds, slow feeds, malformed XML**: Reported in feed status without breaking other hosts' polling.

## Requirements *(mandatory)*

### Functional Requirements

**Reader sign-in**

- **FR-001**: A host site MUST be able to sign a reader in to the embed by supplying a signed reader token that identifies the host, the host's reader id, the reader's verified email, optionally a name and avatar image address, and issue and expiry times.
- **FR-002**: The system MUST accept a token only if it is signed with the host's current sign-in key (or the previous key within 1 hour of rotation), names the host it was presented for, is unexpired, and its lifetime does not exceed the admin-configured maximum (default 24 hours, at most 168).
- **FR-003**: On first use of a host + reader id, the system MUST link it to a forum account and remember the link: to the existing account with the token's email, otherwise to a newly created account (token name and email, email confirmed, username suggested from the name).
- **FR-004**: The system MUST NOT link a token to, or sign in as, a staff account, or an account that is suspended or silenced; such readers are shown the embed as visitors.
- **FR-005**: The system MUST set or refresh the account's avatar from the token's avatar address on creation and whenever it changes, fetching it safely (no access to internal addresses).
- **FR-006**: **Open full discussion** MUST open the topic on the forum in a new tab with the reader signed in as the linked account.
- **FR-007**: The reader's identity inside the embed MUST NOT depend on third-party cookies, MUST NOT create a forum login by itself, and MUST only be accepted by embed endpoints.
- **FR-008**: Readers without a token MUST see the embed as visitors do today plus a **Sign in to comment** button going to the host's sign-in URL, or invoking a site-provided sign-in callback when one is supplied.

**Comments**

- **FR-009**: When commenting is on for the host and the reader is signed in (and meets the minimum trust level setting), the system MUST show a comment box naming the account being used.
- **FR-010**: Comments MUST support Markdown and be subject to the length and rate limits of the reader's trust level, and to spam and watched-word checks.
- **FR-011**: A signed-in host reader MUST be able to comment on any article of a host with commenting on, without belonging to groups that may post in that article's category, but only on topics that (a) are embedded articles of that host, (b) the reader's account can read, and (c) are open for replies.
- **FR-012**: A posted comment MUST appear immediately for the commenter, and the embed MUST refresh the comment list from the response.
- **FR-013**: Readers MUST be able to edit and delete their own embedded comments within the same limits as on the forum.

**Members-only articles**

- **FR-014**: For a topic in a read-restricted category, comments MUST be shown only to readers whose account can read that category; all others MUST see only the comment count and the "Members can join this conversation" teaser, with no comment text, authors or avatars.
- **FR-015**: Changes to a reader's access to the category MUST be reflected the next time they load an article.
- **FR-016**: Comment pages MUST remain cacheable for front-page traffic without serving one reader's view to a reader with different access.

**Host teams**

- **FR-017**: Admins MUST be able to name one host team (a group) per embeddable host; a group may be the team of several hosts.
- **FR-018**: Team members MUST see their hosts under **Embedding** in the user menu and be able to: generate or rotate the sign-in key (shown once; previous key valid for 1 hour), turn commenting on or off, set the sign-in URL, set the article feed URL, choose the category from those the team can create topics in, view feed status, and download the commenter list.
- **FR-019**: Only admins MUST be able to create or delete hosts, name the team, and mark a host as an **Intranet host**, because it widens network reach of the forum.
- **FR-020**: Team members MUST be able to moderate topics and comments in their host's category with hide, delete, close, pin and unlist, and handle flags on them in the review queue.
- **FR-021**: Team moderation rights MUST follow the host's category and team (change of category, change or removal of team, deletion of host) and MUST NOT be removed while another host with the same team still uses the category.
- **FR-022**: Team members MUST NOT receive any member's email address or IP address through any host page, review, moderation or export surface made available by this feature.

**Article feed**

- **FR-023**: When a feed URL is set, the system MUST check it every configured interval (default 15 minutes, minimum 5), create topics for new entries whose link belongs to the host, and update the first post of changed entries.
- **FR-024**: Feeds MAY be RSS 2.0, Atom 1.0 or a sitemap with last-modified dates, up to 5 MB, and at most 100 new entries are imported per check.
- **FR-025**: The host page MUST show the last check's time, HTTP status, entry count and the first 2,000 characters of the response.
- **FR-026**: For hosts not marked Intranet, feed and article fetches MUST keep the forum's normal protections against reaching private networks; for admin-approved Intranet hosts only, those fetches MAY reach the host's private network.
- **FR-027**: A feed URL MUST belong to the host's own domain.

**Reporting and audit**

- **FR-028**: The host page MUST show comments per article and active commenters for the last 30 days.
- **FR-029**: Team members MUST be able to download, for a chosen period, a CSV with one row per reader who commented, containing public profile data, the host's reader id, comments count and last commented time.
- **FR-030**: The staff action log MUST record host team changes, key rotation, host settings changes (actor and changed fields) and commenter list downloads, and MUST NOT record key values.
- **FR-031**: Per host, the system MUST provide counts of comments, commenters, readers signed in and the share of readers who continued on the forum.

**Rollout and settings**

- **FR-032**: Everything in this feature MUST be inactive unless `embed_conversations_enabled` is on (default off). Admins MUST also be able to configure maximum token lifetime (default 24 hours, max 168), feed poll interval (default 15 min, min 5) and minimum trust level for the comment box (default 0).
- **FR-033**: Existing hosts MUST keep working unchanged until a team is named; commenting stays off until a team or admin turns it on. Sites with hosts MUST see an admin notice pointing to the host team setting at general availability.
- **FR-034**: Sign-in keys MUST be stored so they cannot be read back after generation by anyone, including team members and admins.

### Key Entities

- **Embeddable host**: A site allowed to embed comments. Gains a team, a sign-in key (and a short-lived previous key), commenting on/off, sign-in URL, feed URL, intranet flag, last feed check results, and a destination category.
- **Host team**: An ordinary group linked to one or more hosts; its members manage and moderate those hosts.
- **Reader link**: The remembered link between a host, the host's reader id and a forum account. Unique per host and reader id.
- **Embed session**: A reader's recognised state inside the embed, tied to host and reader, lasting until the token's expiry; not a forum login.
- **Reader token**: Short-lived signed statement from a host site about one reader.
- **Embedded article topic**: A topic created for an article of a host, living in the host's category.
- **Feed check result**: Time, status, entry count and response excerpt of the last poll.
- **Commenter**: A forum account that has commented on a host's articles, with comments count and last comment time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A signed-in host reader can post a first comment from the embed in a single step with no new tab, second sign-up or cookie prompt (verified by walkthrough on Safari, Firefox and Chrome with third-party cookies blocked).
- **SC-002**: Reader-to-commenter conversion on design-partner sites reaches at least 8% (baseline 3.1%).
- **SC-003**: 100% of readers matching an existing account by email are shown as that account; zero duplicate accounts are created for the same reader.
- **SC-004**: In testing across all reader types, zero comment texts, authors or avatars from restricted-category articles are shown to readers who cannot read the category.
- **SC-005**: A host team completes setup (key, commenting, feed, category) with no forum-admin involvement after the admin names the team; embedding support tickets fall by 50% within two quarters.
- **SC-006**: Comment pages render in under 300 ms for 95% of requests, and a front-page article with 40,000 views a minute causes no more than one full render per minute per distinct audience.
- **SC-007**: New feed entries have topics within one poll interval (15 minutes by default) of publication in 95% of checks on a healthy feed.
- **SC-008**: A security review finds no path for a host team member to obtain member email or IP addresses, to act as a staff account, or to read or post to topics outside their host.
- **SC-009**: 95% of host-team members in beta rate the host page as sufficient to diagnose a failing feed without asking an admin.

## Assumptions

These resolve the PRD's open questions and conflicts. Where this spec departs from the PRD it says so, so reviewers can overrule it.

- **Open question 1 (key rotation vs sessions)**: Rotating the key does not end existing embed sessions; they run to token expiry (PRD's leaning).
- **Open question 2 (team name in notices)**: Readers see "the moderators", not the team name.
- **Open question 3 (feed backfill)**: The poller does not follow pagination links to backfill older articles in v1.
- **Open question 4 (WordPress snippet)**: Out of scope for this specification; the token format and key are the contract, and published snippets are a separate deliverable.
- **Token lifetime conflict**: The PRD says both "≤ 24 h" and a setting that allows up to 168 h. The configurable setting is authoritative (default 24, max 168).
- **Commenter CSV (departure)**: The PRD asks for "the same columns as the admin user list export", which includes email and IP address and conflicts with goal G5. This spec follows G5: public profile fields plus the host's reader id (so desks can still match to their CRM), comments count and last commented time.
- **Intranet host (departure)**: The PRD lets team members tick this. As it lets the forum reach private networks, only admins may set it; team members see its state.
- **Feed URL domain (addition)**: Feed URLs must belong to the host's domain, because the response excerpt is shown to non-staff team members.
- **Linking safeguards (addition)**: Token-to-account linking never applies to staff, suspended or silenced accounts.
- **Comment scope (addition)**: The ability to comment without category posting rights covers only embedded articles of the token's host that the reader can read and that are open.
- **Moderation reach**: Team moderation is scoped to the host's category; the plan must ensure this does not grant reach beyond that category, and that categories where this would expose unrelated topics can be reviewed by admins.
- **Cache**: Content differing by reader access is served separately per audience; visitors never receive members' views.
- **Trust-level setting**: `embed_comment_box_min_trust_level` hides the comment box from readers below that level.
- **Edit/delete in embed**: Own-comment edit and delete are offered within the embed as well as after continuing on the forum.
- **Beta/GA dates**: Beta 15 Feb 2027, GA 29 Mar 2027 (3.7), as in the PRD.
- **Non-goals (v1)**: Reactions, likes and polls in the embed; uploads; nested replies; per-host themes beyond the existing class name; chat embeds.
- **Dependencies**: Existing embeddable hosts, topic import, groups, category moderation groups, the review queue and the staff action log.
