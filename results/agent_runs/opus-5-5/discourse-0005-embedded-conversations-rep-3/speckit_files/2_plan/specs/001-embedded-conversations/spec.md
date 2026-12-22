# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD — Embedded Conversations (v1.2): sign in, comment and moderate right inside embedded Discourse comments. Readers signed in on the host site comment under the article; each embeddable host gets a host team that runs and moderates its host; members-only articles keep members-only comments. Ships in core behind `embed_conversations_enabled` (off by default), area 'Embedding'."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Signed-in host reader comments under the article (Priority: P1)

Ana is signed in on her newspaper's website. The article page passes the embed a short-lived reader token that the newspaper signed for her. Without leaving the page, opening a new tab, or answering a cookie prompt, Ana sees the comments, a comment box labelled "Commenting as **ana_k**", writes a comment and sees it appear straight away. Her comment is posted under her forum account, with her usual username, avatar, badges and trust level.

**Why this priority**: This is the core reason for the feature (goals G1, G2). Today only 3.1% of readers who click "Continue discussion" go on to post; commenting in place is what moves that number.

**Independent Test**: Configure one embeddable host with a sign-in key and commenting turned on, load an embedded article with a valid reader token, post a comment and check that it appears in the embed and on the forum topic under the expected account.

**Acceptance Scenarios**:

1. **Given** a host with commenting on and a valid reader token for a reader who has never used the embed and has no forum account, **When** the embed loads, **Then** a forum account is created for the reader from the token's name and email, the reader is remembered as linked to that host identity, and the comment box shows "Commenting as <username>".
2. **Given** a signed-in host reader, **When** they submit a comment, **Then** the comment is posted as a reply to the article's topic under their account and the comment list in the embed is redrawn including their new comment, without waiting for any page cache to expire.
3. **Given** a reader token whose signature, host, issue time or expiry is invalid, **When** the embed loads, **Then** the reader is treated as a visitor (read-only) and no account is created or linked.
4. **Given** a host with commenting off, **When** a signed-in host reader loads the embed, **Then** comments are shown but no comment box is offered and any attempt to post is refused.
5. **Given** a signed-in host reader whose trust level is below the configured minimum for the comment box, **When** the embed loads, **Then** no comment box is offered and posting is refused.
6. **Given** a reader who posted a comment from the embed, **When** they edit or delete it within the period the forum allows for their own posts, **Then** the change is applied; another reader cannot edit or delete it.
7. **Given** a signed-in host reader, **When** they submit a comment that is too long, too fast (rate limit), or blocked by watched words/spam checks, **Then** the comment is refused with a clear, translatable message and nothing is posted.

---

### User Story 2 - Reader with an existing forum account keeps one identity and continues on the forum (Priority: P1)

Ana already has a forum account with the same email address she uses on the newspaper. The first time the newspaper signs her in to the embed, she is asked once to confirm that this forum account is hers; after that, every comment she makes from the embed appears under her existing account. When she clicks **Open full discussion**, the forum opens on the topic in a new tab and she is already signed in.

**Why this priority**: G2 ("Fieldnote: learners who are already on the forum must not end up with a second account") is a design-partner requirement, and continuing on the forum is how readers reach reactions, likes and polls that the embed does not offer.

**Independent Test**: Create a forum account, issue a reader token with the same email, confirm the link, post from the embed and check the post's author; then use **Open full discussion** and check that the new tab is signed in as that account.

**Acceptance Scenarios**:

1. **Given** a reader token whose email matches an existing forum account that is not yet linked to that host identity, **When** the reader first uses the embed, **Then** no second account is created, and the link to the existing account becomes active only after the account owner confirms it (for example by following a one-time link sent to that account's email address, or by signing in to the forum).
2. **Given** an existing account that belongs to an admin or moderator, or that has two-factor authentication or a security key turned on, **When** a reader token with that account's email is used, **Then** the embed does not sign in as that account until the owner has confirmed the link; once confirmed, the embed may post as that account, but **Open full discussion** still requires the owner to sign in to the forum normally.
3. **Given** a reader whose host identity is linked (confirmed or created by the host), **When** they click **Open full discussion**, **Then** the topic opens in a new tab and they are signed in to the forum as the linked account, with no third-party cookie and no cookie prompt involved.
4. **Given** a reader token with an avatar URL, **When** the account is created or the avatar URL in a later token differs from the last one used, **Then** the account's avatar is updated from that URL; if the image cannot be fetched, the existing avatar is kept.
5. **Given** a reader who is not signed in on the host site, **When** the embed loads, **Then** they see the comments as visitors do today and a **Sign in to comment** button that sends them to the host's sign-in page (or, if the host page provided its own sign-in callback, calls it instead).

---

### User Story 3 - Members-only articles keep members-only comments (Priority: P1)

An article lives in a category that only subscribers can read. A subscriber who is signed in through the embed sees all the comments and the comment box. A visitor, or a signed-in reader who is not a subscriber, sees only the number of comments and the teaser "Members can join this conversation".

**Why this priority**: G4 is a hard requirement from publishers; leaking subscriber-only discussion to the public is a data and trust failure.

**Independent Test**: Put an embedded article's topic in a read-restricted category, load the embed as a visitor, as a non-member reader and as a member reader, and check what each sees — including when the requests are made one after another within the caching period.

**Acceptance Scenarios**:

1. **Given** an article in a read-restricted category, **When** a visitor loads the embed, **Then** they see the comment count and the teaser and no comment content, usernames or avatars.
2. **Given** an article in a read-restricted category, **When** a signed-in reader whose forum account can read the category loads the embed, **Then** they see the comments and (if commenting is on) the comment box.
3. **Given** a member reader just loaded a restricted article, **When** a visitor loads the same article a few seconds later, **Then** the visitor still sees only the count and teaser (a member's view is never reused for anyone else).
4. **Given** a reader who was removed from the category's groups, **When** they next load an article, **Then** they see only the count and teaser and cannot post; a reader added to the groups sees the comments on their next load.
5. **Given** a reader who cannot read the article's category, **When** they attempt to post a comment to it by any means, **Then** the post is refused.

---

### User Story 4 - Host team sets up and runs its host (Priority: P2)

An admin creates the embeddable host `culture.meridianpress.example` and names the `culture-desk` group as its host team. Tom, the desk lead, opens **Embedding** in his user menu, picks the host and, on the host page, generates a sign-in key, copies it into the CMS, turns commenting on, sets the sign-in URL and the article feed URL, and later moves new articles to a different category — all without asking a forum admin.

**Why this priority**: G3 — publishers with many desks cannot route every change through two forum admins. It depends on Story 1 being useful but can be built and tested on its own.

**Independent Test**: As a non-staff member of the team group, open the host page and change each setting; as a non-member, check that the host page and its actions are refused.

**Acceptance Scenarios**:

1. **Given** an admin in Admin > Embedding, **When** they pick a group as a host's team, **Then** the host has that one team, the same group may be the team of other hosts, and the change is recorded in the staff action log.
2. **Given** a member of a host's team, **When** they open the user menu, **Then** they see an **Embedding** entry listing exactly the hosts their groups are the team of; users in no host team do not see the entry.
3. **Given** a host team member on the host page, **When** they generate a sign-in key, **Then** the key is shown once, is never shown again, and the action is recorded in the staff action log without the key.
4. **Given** a host with a key, **When** a team member rotates it, **Then** tokens signed with the previous key keep working for 1 hour and are refused after that; existing embed sign-ins continue until their token expires.
5. **Given** a key that may have leaked, **When** a team member or admin chooses **Revoke immediately**, **Then** the previous key stops working at once and every current embed sign-in for that host ends.
6. **Given** a host team member, **When** they set the sign-in URL, **Then** only `http`/`https` URLs on the host's own domain (or its subdomains) are accepted.
7. **Given** a host team member, **When** they choose the category new articles go into, **Then** only categories that the team group can create topics in and that an admin has allowed for that host are offered, and only newly imported articles are affected.
8. **Given** a user who is not in the host's team and is not an admin, **When** they request the host page or any of its actions, **Then** the request is refused as not found.
9. **Given** any change of settings on the host page, **Then** the change is recorded in the staff action log with the acting user and the changed fields (never the key value).

---

### User Story 5 - Host team moderates comments under its articles (Priority: P2)

A reader flags a comment under a Culture article. The flag appears in the review queue of the Culture desk members, who hide the comment and close the topic for the night. The forum moderators don't have to do anything.

**Why this priority**: "Let our editors moderate their own comments" is the third most common embedding ticket; it completes G3.

**Independent Test**: Flag a comment on a host's article topic and check that a host team member sees and can act on it in the review queue, and can hide, delete, close, pin and unlist on that topic; then check that the same member cannot moderate a topic in the same category that does not belong to their host.

**Acceptance Scenarios**:

1. **Given** a flagged comment on a topic of one of the host's articles, **When** a host team member opens the review queue, **Then** the flag is listed and they can act on it with the usual review actions.
2. **Given** a topic of one of the host's articles, **When** a host team member uses the post and topic moderation tools, **Then** hide, delete, close, pin and unlist work as they do for category moderators, and the actions appear in the staff action log and review history.
3. **Given** a topic in the same category that is not an article of the team's host (a regular forum topic, or another host's article), **When** a host team member tries to moderate it or view its flags, **Then** they cannot.
4. **Given** a host team member moderating a comment, **When** they view the commenter, **Then** they see only the public profile (username, name, avatar, public stats) and never the commenter's email addresses or IP addresses.
5. **Given** a host that loses its team or is deleted, **When** the change is saved, **Then** the former team loses moderation of that host's article topics, unless the same group is still the team of another host that owns those topics.

---

### User Story 6 - Article feed opens comments as soon as an article is published (Priority: P2)

The host team sets the section's RSS, Atom or sitemap feed URL. The forum checks the feed regularly and creates a topic for each new article whose link belongs to the host, so comments are open before anyone visits. The host page shows the last check's time, HTTP status, entry count and the start of the response, so the team can fix a broken feed on its own.

**Why this priority**: "New articles don't appear until someone visits" is a common ticket and the Northwind and Meridian flows depend on it; it is independent of commenting.

**Independent Test**: Set a feed URL on a test host, run a feed check, and verify topics are created only for entries on the host's domain and that the status is shown on the host page.

**Acceptance Scenarios**:

1. **Given** a host with a feed URL, **When** the feed is due (every `embed_feed_poll_minutes`, default 15, minimum 5), **Then** the forum fetches it and creates topics for new entries whose link is allowed for the host, in the host's current category.
2. **Given** an entry that changed since the last import, **When** the feed is checked, **Then** the topic's first post is updated as the existing embed import does.
3. **Given** a feed with entries linking outside the host's domain, **When** the feed is checked, **Then** those entries are ignored.
4. **Given** a feed larger than 5 MB or with more than 100 new entries, **When** the feed is checked, **Then** at most 100 entries are imported and an oversized feed is refused with a clear status.
5. **Given** any feed check, **Then** the host page shows its time, HTTP status, number of entries and the first 2,000 characters of the response.
6. **Given** a feed URL that is not on the host's domain, **When** a host team member saves it, **Then** it is refused.
7. **Given** a host that is not marked as an intranet host, **When** the feed URL (or a redirect from it) points to a private, loopback, link-local or otherwise internal address, **Then** the fetch is refused and the status says so without showing any response content.

---

### User Story 7 - Intranet host (Priority: P3)

Northwind runs its forum inside its own network. Its engineering blog resolves to an internal address. An admin marks the blog's host as an **Intranet host** and allows the blog's internal address range; the blog's team sets the Atom feed, new posts get topics within 15 minutes, and employees sign in to the embed with their intranet SSO token and comment.

**Why this priority**: Needed by one design partner (self-hosted); depends on Story 6.

**Independent Test**: On a test site, configure an intranet host with an admin-approved private range and check that feed checks and article imports reach that range and nothing else.

**Acceptance Scenarios**:

1. **Given** a host marked as an intranet host by an admin, **When** its feed and articles are fetched, **Then** the fetch may reach addresses inside the private ranges the admin approved for that host, and only for the host's own domain.
2. **Given** an intranet host, **When** a fetch (or redirect) targets an address outside the approved ranges — including cloud metadata and link-local addresses, loopback, or other internal services — **Then** it is refused.
3. **Given** a host team member who is not an admin, **When** they try to mark a host as an intranet host or change its approved ranges, **Then** the change is refused; they can see whether the host is marked.

---

### User Story 8 - Host reporting and commenter list (Priority: P3)

The host page shows comments per article and active commenters over the last 30 days. A host team member downloads the commenter list for a chosen period as a CSV to match commenters with the publisher's subscriber records.

**Why this priority**: Useful for publishers but not required for readers to comment or for teams to moderate.

**Independent Test**: With comments from several readers on a host's articles, open the host page and download the CSV; check the counts, the columns, and that no contact or network data is present.

**Acceptance Scenarios**:

1. **Given** a host with comments, **When** a team member opens the host page, **Then** they see comments per article and the number of active commenters over the last 30 days.
2. **Given** a team member, **When** they download the commenter list for a period, **Then** they get one row per reader who commented on the host's articles in that period, with public profile fields, the reader's identifier on the host (the token's `sub`, when the reader came through that host), `comments_count` and `last_commented_at`.
3. **Given** the commenter list, **Then** it never contains email addresses, IP addresses, or any other field that is not visible on the reader's public profile, and the download is recorded in the staff action log.

---

### Edge Cases

- **Token replay across hosts**: a valid token for host A is presented on an article of host B, or its `host` claim doesn't match the host whose key verifies it → treated as a visitor; posting refused.
- **Posting to a topic that is not the host's article**: a reader's post names a topic that is not an embedded article of the token's host (a different host's article, a regular forum topic, a private message, a restricted topic the reader can't read, a closed, archived or deleted topic) → refused.
- **Token lifetime**: `exp` more than `embed_reader_token_max_age_hours` (default 24, max 168) after `iat`, `iat` in the future beyond a small clock-skew allowance, or missing required claims → refused.
- **Rotated key**: a token signed with the previous key is accepted only within 1 hour of rotation; after **Revoke immediately**, never.
- **Two hosts, same reader**: the same `sub` on different hosts is a different host identity; the same email on two hosts leads to the same forum account only through the confirmed-link rule.
- **Suspended, silenced, deactivated or staged account**: a suspended or silenced reader cannot post; a staged account matching the token email may be taken over by the reader as on normal signup; an anonymous account is never linked.
- **Email already used by a different linked host identity**: the second link also needs owner confirmation; it does not replace the first.
- **Host deleted or team removed** while readers are signed in: their embed sign-ins end; posting is refused.
- **Feature flag turned off**: the embed reverts to today's read-only behaviour; host pages and sign-in are unavailable; data is kept.
- **Commenting turned off mid-session**: the next post attempt is refused with a message; the box disappears on the next load.
- **Flood of new readers**: account creation and sign-ins from a single host are rate-limited so a misbehaving host cannot create unlimited accounts.
- **Avatar URL pointing to an internal address**: refused under the normal outbound-request protections; the avatar is left unchanged.
- **Feed unreachable, malformed or not RSS/Atom/sitemap**: status recorded with HTTP status and error, nothing imported, next check at the normal interval.
- **Group chosen as team is an automatic group** (e.g. trust-level or "everyone"-style groups): not allowed.
- **Sign-in URL with a non-HTTP scheme** (e.g. `javascript:`): refused.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability

- **FR-001**: All capabilities in this specification MUST be available only while the site setting `embed_conversations_enabled` is on (default off). When it is off, the embed behaves exactly as today.
- **FR-002**: Existing embeddable hosts MUST keep working unchanged until an admin names a team; commenting MUST be off for every host until a team member or admin turns it on.

#### Reader sign-in

- **FR-003**: A host page MUST be able to sign a reader in to the embed by passing a reader token. The token MUST be signed with the host's current sign-in key (or its previous key during the 1-hour rotation grace period) and carry the claims `host`, `sub`, `email`, `iat`, `exp`, and optionally `name` and `avatar_url`.
- **FR-004**: The system MUST reject a token whose signature does not verify, whose `host` is not the host that issued it and that owns the article being viewed, whose `exp` is in the past, whose `exp` is more than `embed_reader_token_max_age_hours` after `iat`, or that lacks a required claim. A rejected token MUST leave the reader as a visitor.
- **FR-005**: The reader's identity MUST be determined only from a token sent by the embed on each request; the embed MUST NOT require third-party cookies or a browser storage-access prompt.
- **FR-006**: On first use of a valid token, the system MUST remember a link between the host's reader (`host` + `sub`) and one forum account. Subsequent tokens with the same `host` + `sub` MUST resolve to the same account even if the email claim changes.
- **FR-007**: If no forum account has the token's email, the system MUST create one with the token's name and email (email treated as confirmed) and a username suggested from the name.
- **FR-008**: If a forum account with the token's email already exists, the system MUST NOT create a second account, and MUST NOT act as that account until the account owner has confirmed the link (by a one-time confirmation sent to the account's email address, or by signing in to the forum and approving the link). Until confirmed, the reader is told that a confirmation was sent and sees the embed as a visitor.
- **FR-009**: The system MUST NOT create a full forum sign-in (**Open full discussion**) from a reader token for accounts that are admins or moderators or that have two-factor authentication or security keys enabled; such readers continue on the forum through the forum's normal sign-in.
- **FR-010**: The reader's avatar MUST be set from the token's `avatar_url` when the account is created through the embed, and updated when a later token carries a different `avatar_url`. Fetching the avatar MUST use the forum's normal outbound-request protections.
- **FR-011**: A signed-in reader's embed session MUST last no longer than the token's `exp`, MUST NOT be a forum login, and MUST only be accepted for embed requests for the same host.
- **FR-012**: **Open full discussion** MUST open the topic on the forum in a new tab with the reader signed in as the linked account (subject to FR-009), using a single-use, short-lived (at most 1 minute) hand-off that works without third-party cookies.
- **FR-013**: Readers who are not signed in on the host site MUST see the embed as visitors do today, plus a **Sign in to comment** button that goes to the host's sign-in URL, or calls the host page's sign-in callback when one is provided.
- **FR-014**: Reader sign-ins and account creation MUST be rate-limited per host and per network address.

#### Comments

- **FR-015**: When commenting is on for the host, the reader is signed in, the reader's account meets `embed_comment_box_min_trust_level` (default 0) and can post (not suspended or silenced), a comment box MUST appear under the comments, showing "Commenting as <username>".
- **FR-016**: A comment MUST be accepted only as a reply to the topic of an embedded article that belongs to the token's host, that is open (not closed, archived or deleted), and that the reader's account can read. The reader does NOT need permission to create posts in the article's category.
- **FR-017**: Comments MUST be Markdown and MUST be subject to the post-length limits, rate limits, watched words, spam checks and review/approval rules that apply to the reader's account on the forum.
- **FR-018**: After posting, the commenter MUST see the refreshed comment list including their comment immediately.
- **FR-019**: A reader MUST be able to edit and delete their own embedded comments under the same rules and time limits as on the forum, and MUST NOT be able to edit or delete anyone else's.
- **FR-020**: The embed MUST NOT offer reactions, likes, polls, uploads or nested replies; comments are shown in post order as today.

#### Members-only articles

- **FR-021**: For an article whose topic is in a read-restricted category, the comment list (content, authors, avatars) MUST be shown only to signed-in readers whose forum account can read that category; everyone else MUST see only the comment count and the "Members can join this conversation" teaser.
- **FR-022**: Changes to a reader's group membership MUST take effect the next time they load an article.
- **FR-023**: A page rendered for a signed-in reader MUST NOT be stored in or served from any cache shared with other readers or visitors. Visitor pages MAY keep the existing one-minute shared cache.

#### Host teams

- **FR-024**: In Admin > Embedding, an admin MUST be able to name one host team (a group) per embeddable host; a group MAY be the team of several hosts. Automatic groups MUST NOT be selectable.
- **FR-025**: Group owners MUST be able to manage team membership exactly as for any group; no new membership tooling is introduced.
- **FR-026**: Host team members MUST see their hosts under **Embedding** in the user menu, and MUST be able to open the host page only for hosts whose team they belong to. Admins MUST be able to open every host page.
- **FR-027**: On the host page, team members and admins MUST be able to:
  - generate or rotate the sign-in key (shown once; previous key valid for 1 hour after rotation),
  - revoke the previous key and end all current embed sign-ins at once,
  - turn commenting on or off,
  - set the sign-in URL (`http`/`https` only, on the host's domain or a subdomain),
  - set the article feed URL (RSS 2.0, Atom 1.0 or sitemap; on the host's domain or a subdomain),
  - choose the category new articles go into, among categories the team group can create topics in and that an admin allowed for the host,
  - see the last feed check status and the reporting of FR-039–FR-041.
- **FR-028**: Only admins MUST be able to mark a host as an **Intranet host** and set the private address ranges it may reach; host team members MUST be able to see the flag but not change it.
- **FR-029**: Every host-page change MUST be recorded in the staff action log: `embed_host_team_changed` (admin), `embed_host_key_rotated` (including revocations), `embed_host_settings_changed` (with changed field names and non-secret values), `embed_commenter_list_downloaded`. Sign-in keys MUST never be logged or shown after creation and MUST be stored encrypted.

#### Host team moderation

- **FR-030**: Host team members MUST be able to moderate the topics of their host's articles and the comments in them with the same tools category moderators have — review queue and flags, hide, delete, close, pin, unlist and the post admin menu.
- **FR-031**: Host team moderation rights MUST be limited to the topics of their host's embedded articles. They MUST NOT extend to other topics in the same category, to other hosts' articles, or to any other category, and changing a host's category MUST NOT grant moderation over additional content.
- **FR-032**: When a host loses its team, changes team, or is deleted, the former team's moderation rights over that host's article topics MUST be removed.
- **FR-033**: Host team members MUST only see readers' public profile information (username, name, avatar, public stats). They MUST NOT be shown readers' email addresses or IP addresses through the host page, the commenter list, the review queue or any moderation tool, unless they separately hold a forum role that already allows it.
- **FR-034**: Host team moderation MUST appear in the staff action log and review history like any category moderator's actions.

#### Article feed

- **FR-035**: When a feed URL is set, the system MUST check it every `embed_feed_poll_minutes` (default 15, minimum 5) and create topics for new entries whose link is allowed for the host, in the host's current category; changed entries MUST update the topic's first post as the existing embed import does.
- **FR-036**: Feeds larger than 5 MB MUST be refused; at most 100 new entries MUST be imported per check. Older pages of a feed MUST NOT be followed (no backfill).
- **FR-037**: After each check, the host page MUST show its time, HTTP status, number of entries and the first 2,000 characters of the response. When the fetch was refused by outbound-request protections, no response content is shown.
- **FR-038**: Feed checks and article imports MUST use the forum's normal outbound-request protections (including for each redirect). For an intranet host, the only relaxation MUST be that addresses inside the admin-approved private ranges for that host are allowed; link-local and cloud-metadata addresses and loopback MUST remain blocked.

#### Host reporting

- **FR-039**: The host page MUST show comments per article and active commenters for the last 30 days.
- **FR-040**: Host team members and admins MUST be able to download a CSV commenter list for a chosen period (up to 365 days): one row per reader who commented on the host's articles in that period, with username, name, profile URL, trust level, account creation date, the reader's host identifier (`sub`) when known for this host, `comments_count` and `last_commented_at`.
- **FR-041**: The commenter list MUST NOT contain email addresses, IP addresses or other non-public fields.

#### Configuration

- **FR-042**: The system MUST provide the admin-only site settings `embed_conversations_enabled` (default false), `embed_reader_token_max_age_hours` (default 24, max 168), `embed_feed_poll_minutes` (default 15, min 5) and `embed_comment_box_min_trust_level` (default 0), in the "Embedding" area.
- **FR-043**: All new user-facing strings MUST be translatable and use sentence case.
- **FR-044**: Once the feature is generally available, sites with embeddable hosts MUST see an admin notice pointing to the host team setting.

### Key Entities *(include if feature involves data)*

- **Embeddable host** (existing, extended): a site whose articles embed forum comments. Gains: host team (optional group), sign-in key and previous key with grace expiry, commenting on/off, sign-in URL, feed URL, intranet flag with approved private ranges (admin-only), allowed categories (admin-chosen), and the last feed check result (time, status, entry count, excerpt). Its category remains where new articles go.
- **Host team**: an existing forum group named by an admin as the team of one or more hosts. Membership grants host-page access and moderation scoped to the host's article topics.
- **Reader link**: the remembered link between a host's reader (host + `sub`) and one forum account, with whether it was created by the host or confirmed by the existing account's owner. Unique per host and `sub`.
- **Embed session**: a short-lived, host-scoped sign-in of a reader in the embed, ending at the token's expiry or on key revocation; not a forum login.
- **Article topic**: the forum topic created for an article (existing embedded-topic record), which ties a topic to its host and is the unit that host team moderation and commenting are scoped to.
- **Embedded comment**: an ordinary forum post made as a reply to an article topic from the embed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A signed-in host reader can post a comment from the article page in one step, with no new tab, second sign-up or cookie prompt, in under 30 seconds from page load in usability testing.
- **SC-002**: Reader-to-commenter conversion on design-partner sites reaches at least 8% (from 3.1%) within 60 days of beta.
- **SC-003**: 95% of comment-list loads complete in under 300 ms, and a single article on a publisher's front page (up to 40k views per minute) causes no more than one full render per minute for visitors.
- **SC-004**: Zero readers with an existing forum account end up with a second account through the embed in design-partner testing.
- **SC-005**: In security testing, no visitor or non-member ever sees members-only comment content, and no host team member can obtain a reader's email or IP address, sign in as a pre-existing account they don't own, moderate content outside their host's articles, or make the forum fetch an address outside the permitted ranges.
- **SC-006**: Host teams complete setup (key, commenting, feed, category) without contacting a forum admin in 100% of design-partner onboardings, and embedding support tickets fall by 50% within two quarters of GA.
- **SC-007**: New articles published to a configured feed have their comment topic within 15 minutes (default poll interval) in 99% of cases where the feed is reachable.

## Assumptions

Decisions made where the PRD was silent, ambiguous, or where its proposed design would undermine its own goals (G4, G5) or the forum's security. No stakeholder was available; each is recorded here for review.

- **Linking existing accounts requires owner confirmation** (FR-008, FR-009). The PRD links automatically by email. Because any host team controls its sign-in key and can mint tokens with any email, automatic linking would let a host team (including outside agencies) post as, and via **Open full discussion** sign in as, any forum account — including admins. Requiring a one-time confirmation preserves G2 (one identity) at the cost of one extra step for existing members; full forum sign-in from the embed is also withheld for staff and 2FA-protected accounts. Accounts created by the host remain zero-step.
- **Commenting is scoped to the host's own articles** (FR-016). The PRD posts to the `topic_id` the client sends, with category permissions skipped. Without the scoping, a reader token could post into any topic, including restricted categories and private messages.
- **Signed-in pages are never shared-cached** (FR-023). The PRD keeps the one-minute anonymous cache for the comment page; a members-only view rendered for a member must not be reused for visitors (G4). Visitor pages keep the cache, which is what carries front-page load (G6).
- **Host team moderation is scoped to the host's article topics** (FR-031), rather than making the team a moderator of the whole category as PRD §7.4 proposes. Category-wide moderation would give a desk or agency moderation (and review-queue visibility) over every topic in a shared category such as *Members*, and choosing a broad category would escalate their rights. Admins also choose which categories each host may use.
- **Commenter list excludes contact and network data** (FR-040, FR-041). The PRD asks for "the same columns as the admin user list export", which include emails and IP addresses; this contradicts G5 and Meridian's DPO condition. Desks match readers to their CRM through the host identifier (`sub`) instead, which the host already owns.
- **Intranet host is admin-only and range-limited** (FR-028, FR-038). The PRD lets host teams tick **Intranet host**, which disables outbound-request protections, while the host page shows 2,000 characters of each response. Together these would let a non-staff team read internal services (e.g. cloud metadata). Admins mark intranet hosts and approve the private ranges; metadata, link-local and loopback stay blocked. Feed and sign-in URLs must be on the host's domain.
- **Key rotation does not end sessions; revocation does** (resolves PRD open question 1). Routine rotation lets sessions run to `exp` (Meridian rotates monthly). A separate **Revoke immediately** action handles leaked keys.
- **Moderation notices to readers say "the moderators"** (resolves open question 2), as for any category moderator today; showing the team name can follow later.
- **No feed backfill in v1** (resolves open question 3).
- **WordPress plugin packaging** (open question 4) is out of scope for this repository; the forum only provides the token format and published snippets.
- **Open full discussion hand-off** uses a single-use, short-lived link opened in the new tab rather than a cookie set from inside the iframe, because browsers that block third-party cookies would also block a cookie set from the iframe's request.
- **Commenter list period** is limited to 365 days to bound export cost.
- **Automatic groups** cannot be host teams, since that would make every user (or every user at a trust level) a host team member.
- **Clock skew** of up to 60 seconds is tolerated on `iat`.
- Uses existing forum behaviour for: post rules and rate limits, the embedded-article import and URL matching, group ownership and membership, the review queue, the staff action log, and outbound-request protections.
- Out of scope (v1): reactions, likes and polls in the embed; uploads; nested replies; per-host themes beyond the existing class name; chat embeds; the per-host analytics dashboard beyond FR-039 (comments, commenters, readers signed in and continuation rate are tracked as metrics, not shown on the host page).
