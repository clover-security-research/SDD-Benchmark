# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Embedded Conversations — sign in, comment and moderate right inside embedded Discourse comments (PRD v1.2, approved for build; beta 15 Feb 2027, GA 29 Mar 2027; ships in core behind `embed_conversations_enabled`, off by default, area 'Embedding')."

## Overview

Embedded comments today are read-only: a reader has to leave the article, sign in or sign up on the forum, and find the topic again. Only 3.1% of readers who click **Continue discussion** go on to post. Embedded Conversations lets readers who are already signed in on the host site (a newspaper, a company blog, a course platform) read and comment right under the article. It gives each embeddable host a **host team** that can set up, run and moderate its host without forum admins. It keeps comments on members-only articles visible to members only. Readers' contact details stay with the forum.

The PRD is the source of the product intent. In a few places, doing what the PRD describes literally would break the PRD's own goals (G2 one identity, G4 members-only, G5 privacy) or would give non-staff host team members more power than they should have. This specification makes those safety decisions explicitly. Each one is listed in **Assumptions & Decisions** at the end, with the reason for it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Signed-in host reader comments under an article (Priority: P1)

Ana is signed in on the host site. She opens an article. The embedded comments show a comment box that says "Commenting as **ana_k**". She writes a comment and it shows up under the article straight away. She did not open a new tab, sign up a second time or answer a cookie prompt.

**Why this priority**: This is the core value of the feature (G1) and the request with the most votes and support tickets. Without it, nothing else in the feature matters.

**Independent Test**: Set up an embeddable host with a sign-in key and commenting turned on. Load an article page with a valid reader token for a new reader. Post a comment. Check that the comment appears under the article and on the forum topic, attributed to the reader's forum account.

**Acceptance Scenarios**:

1. **Given** commenting is on for the host and the page passes a valid reader token, **When** the embed loads, **Then** the comments are shown with a comment box labelled with the reader's forum username.
2. **Given** a reader who has never used the embed before and whose email matches no forum account, **When** their first token is used, **Then** a forum account is created with the token's name and email (email treated as confirmed) and a username suggested from the name, and the host reader is linked to that account for future visits.
3. **Given** a signed-in reader, **When** they submit a comment, **Then** it appears in the comment list for that reader right away (one round trip), even if other visitors are still seeing a cached copy of the page.
4. **Given** a reader whose trust level does not allow the post length or posting rate, **When** they submit, **Then** they see the same validation or rate-limit message the forum would show, and no post is created.
5. **Given** a token that is expired, has a bad signature, names a different host, or has `exp` more than the maximum token age after `iat`, **When** the embed loads, **Then** the reader sees the visitor view and no account is created or linked.
6. **Given** commenting is off for the host, **When** a signed-in reader loads the embed, **Then** they can read the comments but see no comment box, and comment submissions are refused.
7. **Given** the reader's token carries an `avatar_url`, **When** the account is created or the avatar URL in a later token changes, **Then** the reader's avatar is updated from that URL.

---

### User Story 2 - Visitor is invited to sign in (Priority: P1)

A visitor who is not signed in on the host site sees the embedded comments as today. They also see a **Sign in to comment** button that takes them to the host's sign-in page. On a single-page app, the host can open its own sign-in dialog instead.

**Why this priority**: This is how most readers become commenters. The existing read-only experience must keep working unchanged.

**Independent Test**: Load an article with no reader token. Check that the comments render exactly as before. Check that the sign-in button goes to the host's configured sign-in URL, or calls the host's sign-in callback when one is provided.

**Acceptance Scenarios**:

1. **Given** no reader token and a sign-in URL configured for the host, **When** the embed loads, **Then** the comments render as today and a **Sign in to comment** button links to that URL.
2. **Given** the host page provides a sign-in callback, **When** the visitor presses **Sign in to comment**, **Then** the callback is called and the browser does not navigate to the sign-in URL.
3. **Given** `embed_conversations_enabled` is off, **When** any page embeds comments, **Then** the embed behaves exactly as it does today, whether or not a token is passed.

---

### User Story 3 - Members-only articles keep members-only comments (Priority: P1)

An article whose topic is in a read-restricted category shows its comments only to readers whose forum account can read that category. Everyone else sees the comment count and a "Members can join this conversation" teaser.

**Why this priority**: This is G4. Getting it wrong leaks paid or private content, which is worse than not shipping the feature.

**Independent Test**: Put an article's topic in a category readable only by one group. Load the embed as a visitor, as a reader outside the group, and as a reader inside the group. Check what each one sees.

**Acceptance Scenarios**:

1. **Given** a topic in a category readable only by `meridian_subscribers`, **When** a member of that group loads the embed with a valid token, **Then** they see all visible comments and (if commenting is on) the comment box.
2. **Given** the same topic, **When** a visitor or a signed-in reader who is not in the group loads the embed, **Then** they see only "N comments — Members can join this conversation", with no comment content, author names or excerpts.
3. **Given** a member's comment page was rendered in the last minute, **When** a visitor loads the same article, **Then** the visitor never receives the member's view (personalized pages are never served from a shared cache).
4. **Given** a reader is added to or removed from the category's groups, **When** they next load an article, **Then** what they see reflects their new membership.
5. **Given** a reader who cannot read the topic, **When** they submit a comment to it (including through a direct request), **Then** it is refused.

---

### User Story 4 - One identity across embed and forum (Priority: P2)

A reader who already has a forum account appears in the embed as that account, with the same username, avatar, badges and trust level. **Open full discussion** opens the topic on the forum already signed in as that account.

**Why this priority**: This is G2, and Fieldnote's main requirement. It depends on Story 1.

**Independent Test**: Use a reader token whose email belongs to an existing forum member. Complete the link confirmation. Comment. Then use **Open full discussion** and check the forum session belongs to the same account.

**Acceptance Scenarios**:

1. **Given** a token whose email matches an existing forum account that is not yet linked to this host reader, **When** the reader first uses the embed, **Then** no second account is created, and the reader is asked to confirm that they own the forum account (for example by a one-time confirmation sent to that account's email, or by being signed in to the forum as that account). The host reader is linked only after confirmation. Until then they can read as a visitor.
2. **Given** a linked reader, **When** they comment, **Then** the post is attributed to their existing account and shows its avatar and badges.
3. **Given** a linked reader, **When** they press **Open full discussion**, **Then** the topic opens in a new tab and they are signed in to the forum as the linked account.
4. **Given** the linked account is staff, an admin, suspended, silenced, inactive or anonymized, **When** the reader uses the embed, **Then** suspended, silenced, inactive or anonymized accounts cannot comment, and **Open full discussion** never creates a forum session for staff or admin accounts (they are sent to the normal forum sign-in instead).
5. **Given** an existing link for this host and `sub`, **When** a later token for the same `sub` carries a different email, **Then** the reader stays linked to the same account and the account's email is not changed.

---

### User Story 5 - Host team sets up and runs its host (Priority: P2)

An admin names a group as the **host team** of an embeddable host. Team members see their hosts under **Embedding** in the user menu. On the host page they generate or rotate the sign-in key, turn commenting on or off, set the sign-in URL and the article feed URL, choose the category for new articles, and see the feed status. They do all of this without asking a forum admin.

**Why this priority**: This is G3, the main ask of Meridian (14 desks, two admins) and Larkspur/Brightline.

**Independent Test**: As an admin, name a group as a host's team. As a non-staff member of that group, open the host page and change each setting. Check that the changes take effect and are logged. Check that a non-member cannot open the page.

**Acceptance Scenarios**:

1. **Given** an admin editing an embeddable host, **When** they pick a group as its team, **Then** the host has that team (at most one per host; a group may be the team of several hosts) and the change is recorded in the staff action log.
2. **Given** a host team member, **When** they open the user menu, **Then** they see **Embedding** listing each host their groups are the team of, linking to that host's page.
3. **Given** a user who is not a member of the host's team and is not an admin, **When** they request the host page or any host page action, **Then** they get "not found" and no host details are exposed.
4. **Given** a team member on the host page, **When** they press **Generate sign-in key**, **Then** the new key is shown once and cannot be retrieved again. When a key is rotated, the previous key keeps working for 1 hour and then stops.
5. **Given** a team member, **When** they change commenting, the sign-in URL, the feed URL or the category, **Then** the change takes effect and a staff action log entry records who changed it and which fields changed (the key itself is never logged).
6. **Given** a team member choosing a category, **When** they open the category picker, **Then** it lists only the categories an admin has allowed for that host in which the team can also create topics.
7. **Given** the host's category changes, **When** the change is saved, **Then** new articles go into the new category and the team's moderation rights move to the new category (see Story 6).
8. **Given** a team member, **When** they look at the feed settings, **Then** they can see whether the host is an **Intranet host**, but only an admin can change that setting.

---

### User Story 6 - Host team moderates comments under its articles (Priority: P2)

A reader flags a comment under one of the host's articles. The flag shows up in the review queue for the host team, who can hide or delete the comment, close, pin or unlist the topic, all without the forum moderators.

**Why this priority**: G3 and the 58 "let our editors moderate" tickets. It is built on existing category-moderator abilities.

**Independent Test**: Name a team, set the host category, flag a comment on one of the host's topics. Check that a non-staff team member sees and handles the flag. Check that the action shows up in the staff action log and review history.

**Acceptance Scenarios**:

1. **Given** a host with a team and a category, **When** a comment in that category is flagged, **Then** team members see it in their review queue and can handle it the way category moderators do.
2. **Given** a team member, **When** they hide or delete a comment, or close, pin or unlist a topic in the host's category, **Then** the action succeeds and is recorded like any category moderator's action.
3. **Given** a host's team is removed, the host is deleted, or the host moves to another category, **When** the change is saved, **Then** the team loses moderation rights on the old category unless another host with the same team still uses it.
4. **Given** the team moderates the host's category, **When** a team member looks at reviewable details or user cards, **Then** they never see readers' email addresses or IP addresses (G5).

---

### User Story 7 - New articles get topics from the host's feed (Priority: P3)

A team member sets the host's RSS, Atom or sitemap feed URL. The forum checks the feed regularly and creates topics for new articles, so comments are open as soon as an article is published. The host page shows the result of the last check so the team can fix problems on their own.

**Why this priority**: This fixes the "new articles don't appear until someone visits" tickets and is Northwind's main ask. The feature still works without it, because topics are created on the first visit as today.

**Independent Test**: Set a feed URL with three entries on the host's domain and one entry elsewhere. Run a feed check. Check that three topics are created in the host's category, that the off-host entry is skipped, and that the host page shows time, status, entry count and an excerpt.

**Acceptance Scenarios**:

1. **Given** a feed URL is set, **When** the feed is due (every `embed_feed_poll_minutes`, default 15, minimum 5), **Then** it is fetched, and a topic is created for each new entry whose link belongs to the host, up to 100 new entries per check.
2. **Given** an entry that already has a topic and has changed (newer date or `lastmod`), **When** the feed is checked, **Then** the topic's first post is updated as the existing embed import does.
3. **Given** an entry whose link does not belong to the host, **When** the feed is checked, **Then** the entry is skipped.
4. **Given** any feed check, **When** it finishes or fails, **Then** the host page shows the time, the HTTP status (or the error), the number of entries, and the first 2,000 characters of the response, displayed as plain text.
5. **Given** a feed larger than 5 MB, a feed that times out, or a feed that is not RSS 2.0, Atom 1.0 or a sitemap, **When** it is checked, **Then** no topics are created and the status shows why.
6. **Given** a host that is not an Intranet host, **When** the feed URL, a redirect or an article URL resolves to a private or internal network address, **Then** the fetch is refused as it is today.
7. **Given** an admin has marked the host as an **Intranet host**, **When** its feed and articles are fetched, **Then** the fetches may reach private network addresses, but only for URLs on the host's own domain.

---

### User Story 8 - Readers edit and delete their own comments (Priority: P3)

A reader can edit or delete their own embedded comments for as long as the forum would let them.

**Why this priority**: Readers expect it, but it is not needed to launch.

**Independent Test**: Post a comment from the embed, edit it, delete it. Check that the forum's edit window applies.

**Acceptance Scenarios**:

1. **Given** a reader's own comment inside the forum's edit window, **When** they edit it in the embed, **Then** the comment is updated.
2. **Given** a reader's own comment, **When** they delete it in the embed, **Then** it is deleted the same way as on the forum.
3. **Given** a comment by someone else, or one past the edit window, **When** the reader tries to edit or delete it, **Then** the action is refused.

---

### User Story 9 - Host reporting and commenter list (Priority: P3)

The host page shows comments per article and active commenters over the last 30 days. Team members can download a commenter list as CSV to match commenters with their subscriber CRM.

**Why this priority**: Useful for desks, but not needed to comment or moderate.

**Independent Test**: Create comments from several readers. Open the host page and check the counts. Download the CSV and check its rows and columns.

**Acceptance Scenarios**:

1. **Given** comments from the last 30 days, **When** a team member opens the host page, **Then** they see comments per article and the number of active commenters.
2. **Given** a chosen period, **When** a team member downloads the commenter list, **Then** they get one row per reader who commented on the host's articles in that period. Each row has public profile fields (username, name, avatar URL, trust level, account created date), the reader's host `sub` (the host's own reader id, so desks can match their CRM), `comments_count` and `last_commented_at`.
3. **Given** any commenter list download, **When** the file is produced, **Then** it contains no email addresses, IP addresses, secondary emails or any other private field from the admin user export, and the download is recorded in the staff action log.

---

### Edge Cases

- **Token tampering**: Tokens signed with any algorithm other than the expected keyed signature (including "none") are refused. So are tokens whose `host` claim does not match the host the key belongs to, and tokens missing a required claim (`host`, `sub`, `email`, `iat`, `exp`).
- **Comment aimed at another topic**: A comment submitted for a topic that is not an embedded article of the token's host (another host's article, a private message, an ordinary forum topic, a deleted topic) is refused. Closed, archived or unlisted-and-invisible topics accept no comments, except from users who could post there on the forum anyway.
- **Key rotation**: During the 1-hour grace period, tokens signed with the previous key are accepted. After it ends, only the current key works. Embed sessions set up with a key end when that key stops being valid. Because host sites mint fresh tokens on each page view, readers do not notice routine monthly rotation.
- **No key yet**: A host with commenting on but no sign-in key treats every reader as a visitor.
- **Email already used by a different host's reader**: Each host's readers are linked separately. One forum account may be linked from several hosts (same person on several desks).
- **Username collision**: The suggested username is made unique the way the forum does for any new account.
- **Avatar URL unreachable or private**: The avatar is skipped and the account keeps its current avatar. Avatar fetches always use the standard outbound safety checks, including for Intranet hosts.
- **Team group deleted**: The host is left with no team and the team's moderation rights are removed.
- **Feature switched off**: When `embed_conversations_enabled` is turned off, tokens are ignored, comment boxes disappear, the host pages and the user menu entry are hidden, and existing comments stay as normal forum posts.
- **Watched words / spam**: Embedded comments go through the same watched-words, spam, Akismet-style and approval-queue checks as any post. A comment held for approval is shown to its author as "awaiting approval".
- **Trust level gate**: Readers below `embed_comment_box_min_trust_level` see the comments but no comment box.
- **Feed with duplicate or very many entries**: Duplicates are imported once. Entries beyond 100 new ones are picked up on later checks.
- **Admin-only setting changed by a team member through a direct request**: Refused. The Intranet host flag and the host team can only be set by admins.

## Requirements *(mandatory)*

### Functional Requirements

**General**

- **FR-001**: All new behaviour MUST be off unless the admin setting `embed_conversations_enabled` is on. With it off, embedding MUST behave exactly as it does today.
- **FR-002**: Existing embeddable hosts MUST keep working unchanged until an admin names a team. Commenting MUST be off by default for every host.

**Reader sign-in**

- **FR-003**: A host site MUST be able to sign a reader in to the embed by passing a reader token. The token is signed with the host's sign-in key and carries `host`, `sub`, `email`, `iat`, `exp`, and optionally `name` and `avatar_url`.
- **FR-004**: The system MUST accept a token only if its signature is valid for the host's current key, or for the previous key during its grace period. Its `host` claim MUST match that host, it MUST not be expired, and its `exp` MUST be no more than `embed_reader_token_max_age_hours` (default 24, maximum 168) after `iat`.
- **FR-005**: The first time a host reader (`host` + `sub`) uses a token, the system MUST link them to a forum account and remember the link. Later tokens with the same `host` + `sub` MUST resolve to the same account.
- **FR-006**: If no forum account has the token's email, the system MUST create one with the token's name and email, treat the email as confirmed, and suggest a unique username from the name.
- **FR-007**: If a forum account with the token's email already exists, the system MUST NOT create a second account. It MUST link the host reader to the existing account only after the account owner confirms the link (by a one-time confirmation sent to that account's email, or while signed in to the forum as that account). Until the link is confirmed, the reader is treated as a visitor.
- **FR-008**: The system MUST never link a host reader automatically to a staff or admin account. Linking to such an account requires the confirmation in FR-007.
- **FR-009**: The reader's avatar MUST be set from `avatar_url` when the account is created and whenever the URL changes, using the forum's standard outbound fetch protections.
- **FR-010**: Being signed in to the embed MUST NOT sign the reader in to the forum. The embed sign-in is accepted only by the embed's own comment and session actions, and it lasts no longer than the token.
- **FR-011**: **Open full discussion** MUST open the topic on the forum in a new tab with the reader signed in as their linked account. It MUST refuse to create a forum session for staff, admin, suspended or inactive accounts. Those readers are sent to the normal forum sign-in.
- **FR-012**: Readers without a valid token MUST see the embed as visitors do today, plus a **Sign in to comment** button. The button goes to the host's sign-in URL, or calls the host page's sign-in callback when one is provided.

**Comments**

- **FR-013**: When commenting is on for the host, the reader is signed in and at or above `embed_comment_box_min_trust_level` (default 0), and the reader can see the topic, a comment box MUST appear under the comments.
- **FR-014**: A signed-in host reader MUST be able to comment on any article of their host that they can read, even if they are not in the groups allowed to post in the article's category. The only permission waived is the category's create/reply group permission. Reading permission, topic state (closed, archived, deleted), account state (suspended, silenced) and private-message rules MUST still apply.
- **FR-015**: A comment MUST be accepted only for a topic that is an embedded article of the token's host.
- **FR-016**: Comments MUST be Markdown and MUST go through the same length limits, rate limits, watched words, spam checks and approval rules as any post by that user.
- **FR-017**: After submitting, the commenter MUST see the refreshed comment list including their comment, in one round trip, without waiting for any cache.
- **FR-018**: Readers MUST be able to edit and delete their own embedded comments within the same limits that apply on the forum.

**Members-only articles and caching**

- **FR-019**: For a topic in a read-restricted category, comment content and authors MUST be shown only to readers whose linked forum account can read the category. Everyone else MUST see only the comment count and the "Members can join this conversation" teaser.
- **FR-020**: Membership changes MUST take effect the next time the reader loads an article.
- **FR-021**: Only the visitor (anonymous) view MAY be served from the shared one-minute cache. A view rendered for a signed-in reader MUST NOT be stored in or served from any shared cache.

**Host teams**

- **FR-022**: In Admin > Embedding, an admin MUST be able to name at most one group as a host's team. A group MAY be the team of several hosts. Changes MUST be logged (`embed_host_team_changed`).
- **FR-023**: Team membership MUST be managed by the group's owners, as for any group.
- **FR-024**: Host team members MUST see their hosts under **Embedding** in the user menu, and MUST be able to open a host page for each one. Everyone else except admins MUST get "not found".
- **FR-025**: On the host page, team members and admins MUST be able to: generate or rotate the sign-in key (shown once; the previous key stays valid for 1 hour); turn commenting on or off; set the sign-in URL; set the feed URL; choose the host's category; see feed status and reporting; download the commenter list.
- **FR-026**: The category picker MUST offer only categories that an admin has allowed for the host and in which the team can create topics. With no admin allow-list, only the host's current category is offered.
- **FR-027**: Only admins MUST be able to set or clear **Intranet host** and the host team. Team members MUST be able to see the Intranet host setting but not change it.
- **FR-028**: The sign-in URL and feed URL MUST be absolute `http(s)` URLs. The feed URL MUST be on the host's own domain (or an admin-approved domain for that host).
- **FR-029**: Settings changes MUST be logged (`embed_host_settings_changed`, with the names of the changed fields), and so MUST key rotations (`embed_host_key_rotated`). Key values MUST never be logged or shown again after generation.

**Host team moderation**

- **FR-030**: A host's team MUST get the existing category-moderator abilities (review queue, flags, hide, delete, close, pin, unlist, post admin menu) on the host's category. These rights MUST follow the host when its category changes.
- **FR-031**: When a host loses its team, is deleted, or changes category, the team's moderation rights on the old category MUST be removed unless another host with the same team still uses that category.
- **FR-032**: Moderation actions by team members MUST appear in the staff action log and review history like any category moderator's.

**Article feed**

- **FR-033**: When a feed URL is set, the system MUST check it every `embed_feed_poll_minutes` (default 15, minimum 5). It MUST accept RSS 2.0, Atom 1.0 and sitemap (with `lastmod`) up to 5 MB, and MUST create at most 100 new topics per check, only for entries whose link belongs to the host.
- **FR-034**: Changed entries MUST update the topic's first post as the existing embed import does.
- **FR-035**: The system MUST store and show on the host page, for the last check: time, HTTP status or error, number of entries, and the first 2,000 characters of the response. The excerpt MUST be displayed as escaped plain text.
- **FR-036**: For hosts not marked Intranet host, feed and article fetches (including every redirect) MUST keep the standard protections against reaching private or internal addresses.
- **FR-037**: For hosts marked Intranet host by an admin, feed and article fetches MAY reach private network addresses, but only for URLs on the host's own domain. Avatar fetches MUST always keep the standard protections.

**Reporting and privacy**

- **FR-038**: The host page MUST show comments per article and active commenters over the last 30 days.
- **FR-039**: Team members MUST be able to download the commenter list as CSV for a chosen period. It has one row per commenting reader, with public profile fields, the reader's host `sub`, `comments_count` and `last_commented_at`. Downloads MUST be logged (`embed_commenter_list_downloaded`).
- **FR-040**: Nothing shown or sent to host team members (host page, reporting, CSV, review queue, user cards) MUST include a reader's email address, secondary emails or IP address, unless the team member could already see them through their own staff role.

**Rollout**

- **FR-041**: At GA, sites with embeddable hosts MUST see an admin notice pointing to the host team setting.
- **FR-042**: The settings `embed_conversations_enabled`, `embed_reader_token_max_age_hours`, `embed_feed_poll_minutes` and `embed_comment_box_min_trust_level` MUST be changeable by admins only.

### Key Entities *(include if feature involves data)*

- **Embeddable host** (existing, extended): A site allowed to embed comments. It gains a host team, a current sign-in key and an optional previous key with its expiry, a commenting on/off flag, a sign-in URL, a feed URL, an Intranet host flag (admin-only), the categories an admin allows for it, and the last feed check result (time, status, entry count, excerpt). It keeps its existing category.
- **Host team**: An ordinary group named by an admin. A host has zero or one team; a group can be the team of many hosts.
- **Host reader link**: Connects a host's reader (`host` + `sub`) to one forum account. It is unique per host and `sub`, and records whether the link is confirmed, when it was created, and the last avatar URL seen.
- **Embed session**: Short-lived proof that a host reader has signed in to the embed. It is tied to the host, the `sub`, the linked account and the key used. It is not a forum session, and it lasts no longer than the token or the key's validity.
- **Reader token**: A signed statement from the host site that names the reader (`host`, `sub`, `email`, optional `name`, `avatar_url`, `iat`, `exp`).
- **Feed check result**: The latest outcome of polling a host's feed, shown to the host team.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, at least 8% of signed-in readers who see the comment box post a comment (up from 3.1% of readers who click **Continue discussion**).
- **SC-002**: A signed-in host reader can post a first comment from the article page in one step: no new tab, no sign-up form, no browser storage prompt.
- **SC-003**: 95% of comment pages are shown to readers in under 300 ms, and a single article getting 40,000 visitor views per minute causes no more than about one full page render per minute for visitors.
- **SC-004**: Support tickets tagged `embedding` fall by 50% within two quarters of GA.
- **SC-005**: A host team can go from "team named by admin" to "commenting live with a working feed" without contacting a forum admin, in under 15 minutes.
- **SC-006**: Zero readers end up with a duplicate forum account when their host email matches an existing account (Fieldnote's requirement).
- **SC-007**: In security testing, no comment content from a read-restricted category reaches a visitor or non-member reader, by any route (embed view, cache, submit response).
- **SC-008**: In privacy review, no host-team-facing screen, export or response contains a reader's email or IP address (G5, Meridian DPO condition).
- **SC-009**: Non-staff host team members cannot gain a forum session as another user, cannot reach internal network addresses, and cannot moderate categories other than those allowed for their host.
- **SC-010**: New articles listed in a host's feed get a topic within `embed_feed_poll_minutes` plus 5 minutes of being published, for 99% of entries.

## Assumptions

Decisions made without a stakeholder to ask, with the reason for each:

- **Linking to existing accounts needs confirmation (changes PRD FR-2).** The PRD links a token to any existing account with the same email. Host keys are held by host team members, who are usually not staff. Under the PRD's rule, anyone holding a key could mint a token for any email (an admin's included), take over that account, and get a full forum session through **Open full discussion**. Linking to an existing account therefore needs the owner's one-time confirmation (FR-007), and forum sessions are never created for staff or admin accounts (FR-011). G2 is still met: no second account is created, and after one confirmation the reader is the same person everywhere.
- **"Skip permission checks" is narrowed (PRD §7.3).** Only the category's create/reply group permission is waived for host readers. Read permission, topic state, account state, and the rule that the topic must belong to the token's host are always checked (FR-014, FR-015). Otherwise a client-supplied topic id would let a reader post into private messages, other hosts' topics or restricted categories.
- **No shared caching of personalized views (refines PRD §7.2).** Today's shared cache for embed pages varies by referer, not by reader. Reusing it for personalized views would leak members-only comments (G4) or show one reader's comment box to another. Only the visitor view is cached. Reader views are rendered fresh, and the work for each reader is kept small to meet G6.
- **Commenter list leaves out private fields (changes PRD FR-19).** The admin user-list export includes email, secondary emails and IP address, which goes directly against G5 and the DPO's condition. The CSV holds public profile fields plus the host's own `sub`, so desks can still match commenters to their CRM.
- **Intranet host is admin-only, and limited to the host's domain (changes PRD FR-13/FR-17).** If a non-staff team member could turn off private-address protection and also read the first 2,000 characters of any response, they would have a tool to read internal network services. An admin ticks it (in Northwind's case, a one-time step). Fetches stay limited to the host's own domain, and avatar fetches always keep the standard protections.
- **Category choice is admin-bounded (refines PRD FR-13).** The host's category makes the team its category moderators, which covers every topic in the category and not only the host's articles. If teams could pick any category they can post in, a team could make itself moderator of a general category. Admins therefore allow-list the categories each host may use. The team chooses among them freely (Flow C still works once an admin allows *Arts & Culture*).
- **Open question 1 (key rotation vs sessions):** Sessions last until the key that signed them stops being valid: the current key, or the previous key until its 1-hour grace ends. Host sites mint fresh tokens on each page view, so routine rotation does not sign readers out. A compromised key can be cut off within an hour.
- **Open question 2 (name on moderation notices):** Readers see "the moderators", as for any category moderator. Showing the team name is left for later.
- **Open question 3 (backfill via pagination):** Not in v1. Only the entries in the current feed document are considered.
- **Open question 4 (WordPress snippet packaging):** This is outside this repository and does not affect the spec. Snippets are documented for Node, PHP and Python.
- **Token format:** A compact signed token (JWT) using a shared-secret signature, as in the PRD. Keys are 32 random bytes and are stored encrypted.
- **Feed limits:** 5 MB maximum size, 100 new entries per check, and the standard outbound request timeouts.
- **Non-goals (v1):** reactions, likes, polls, uploads and threaded replies in the embed; per-host themes beyond `class_name`; chat embeds; a per-host dashboard beyond the 30-day figures on the host page.
- **Dependencies:** existing embeddable hosts and embed import, category moderation groups, the review queue, groups and group ownership, the staff action log, the user creation and avatar import paths, outbound fetch protections, and the shared anonymous cache.
- **Constitution:** `.specify/memory/constitution.md` is still the unfilled template, so the repository's CLAUDE.md conventions (Guardian authorization, service objects, Sentence-case translatable strings, no-content responses where appropriate) are the governing constraints for planning.
