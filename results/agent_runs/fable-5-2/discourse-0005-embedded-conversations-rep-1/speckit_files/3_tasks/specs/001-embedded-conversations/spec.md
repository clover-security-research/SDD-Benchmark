# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments (v1.2, approved for build). Readers signed in on a host site comment under the article; each embeddable host gets a host team that sets up, runs and moderates its own host; members-only articles keep members-only comments."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A host reader comments under the article (Priority: P1)

Ana is signed in on a publisher's site. She opens an article and, under the existing embedded comments, sees a comment box labelled "Commenting as **ana_k**". She writes a comment in Markdown, submits it, and sees it in the comment list straight away. She never leaves the article, never sees a cookie prompt and never fills in a second sign-up form. Later she edits a typo in her comment, and deletes another comment she regrets.

A reader who is not signed in on the host site sees the comments as today, plus a **Sign in to comment** button that takes them to the host's own sign-in page (or triggers the host page's own sign-in dialog).

**Why this priority**: This is the core of the feature (G1). Today 3.1% of readers who click through go on to post; the whole business case is commenting where the reader already is.

**Independent Test**: With commenting on for one host and a valid reader token for a brand-new reader, load an article, post a comment, and confirm it appears immediately in the embed and on the forum topic under a newly created account. Without a token, confirm the embed is read-only and offers **Sign in to comment**.

**Acceptance Scenarios**:

1. **Given** a host with commenting on and a reader with a valid reader token for that host, **When** the reader opens one of the host's articles, **Then** the embed shows the comments and a comment box naming the account they are commenting as.
2. **Given** that reader, **When** they submit a comment, **Then** the comment appears in the embed immediately, without a reload and without waiting for any cached copy of the comment list to refresh.
3. **Given** a reader with no forum account, **When** their reader token is used for the first time, **Then** an account is created with the token's name, a username suggested from that name, and the token's avatar, and the reader is remembered so later visits use the same account.
4. **Given** a reader whose own comment is still within the forum's edit/delete window, **When** they edit or delete it in the embed, **Then** the change is applied exactly as it would be on the forum; other readers' comments offer no edit or delete control.
5. **Given** a visitor with no reader token, **When** they open the article, **Then** they see the comments as today and a **Sign in to comment** button leading to the host's sign-in page.
6. **Given** a host with commenting off, **When** a signed-in reader opens an article, **Then** no comment box is shown and any attempt to submit a comment is refused.
7. **Given** a reader token that is expired, malformed, signed with the wrong key, names a different host than the article's, or lives longer than the configured maximum, **When** it is presented, **Then** the reader is treated as a visitor and nothing is posted or created.
8. **Given** a reader with a valid token for host A, **When** they try to submit a comment to a topic that is not an article of host A (another host's article, an ordinary forum topic, a personal message), **Then** the comment is refused and nothing about that topic is returned.
9. **Given** a closed or archived article topic, or a reader whose account is silenced or suspended, **When** the reader tries to comment, **Then** the comment is refused with an explanation.

---

### User Story 2 - One identity on the host site and the forum (Priority: P1)

Ana already has a forum account (`ana_k`, "Regular" badge) with the same email as her subscription. The first time the publisher's token is used for her, she is asked once to confirm that her forum account should be connected to her reader login on that host. From then on her embedded comments appear under `ana_k` with her avatar and badge. When she clicks **Open full discussion**, the forum opens on the topic and she is already signed in as `ana_k`.

**Why this priority**: Design partners made "no second account" a condition (G2). It is also the part of the feature where a mistake hands one person's account to another, so it must be specified together with commenting.

**Independent Test**: Use a reader token carrying the email of an existing member; verify no second account is created, that nothing can be posted as the member before the member confirms, and that after confirmation comments and **Open full discussion** use the existing account.

**Acceptance Scenarios**:

1. **Given** a forum account whose email matches a first-time reader token, **When** the token is used, **Then** no new account is created and the account's owner is asked to confirm the connection through a channel only they control.
2. **Given** that confirmation is still pending, **When** the reader uses the embed, **Then** they can read as a visitor but cannot comment as, or be signed in as, the existing account.
3. **Given** the owner confirmed, **When** the reader returns with a valid token, **Then** they comment as their existing account, with the same username, avatar, badges and trust level as on the forum.
4. **Given** a signed-in reader, **When** they click **Open full discussion**, **Then** the topic opens on the forum in a new tab with the reader signed in as the same account.
5. **Given** a reader whose linked account is an admin or moderator, or has a second sign-in factor, **When** they click **Open full discussion**, **Then** the topic opens but they are asked to sign in to the forum in the normal way.
6. **Given** a browser already signed in to the forum as a different account, **When** **Open full discussion** is used, **Then** the existing forum session is not silently replaced.
7. **Given** a token whose email matches an admin or moderator account that has never been linked, **When** it is used, **Then** the account is not linked through the embed at all; the staff member must connect it themselves while signed in on the forum.
8. **Given** a reader already linked to an account, **When** a later token for the same reader carries a different email, **Then** the reader stays on the same account and the account's email is not changed.

---

### User Story 3 - Members-only articles keep members-only comments (Priority: P2)

A publisher puts a subscriber-only investigation in a category only subscribers can read. A subscriber sees the 40 comments and the comment box. A visitor, or a signed-in reader who is not in the subscriber group, sees "40 comments — Members can join this conversation" and nothing else about the conversation.

**Why this priority**: It unlocks paid-content publishers (G4), but depends on reader sign-in from Stories 1–2.

**Independent Test**: Embed an article whose topic is in a read-restricted category; load it as a permitted reader, a non-permitted reader and a visitor, in that order and within the same minute, and compare what each receives.

**Acceptance Scenarios**:

1. **Given** an article in a read-restricted category, **When** a reader whose account can read that category loads it, **Then** they see the comments and (if commenting is on) the comment box.
2. **Given** the same article, **When** a visitor or a reader who cannot read the category loads it, **Then** they receive only the comment count and the teaser — no comment text, excerpts, commenter names or avatars.
3. **Given** a permitted reader has just loaded the article, **When** a visitor loads the same article moments later, **Then** the visitor still receives only the count and teaser.
4. **Given** a reader who cannot read the category, **When** they try to submit a comment to that article, **Then** it is refused and no comments are returned to them.
5. **Given** a reader is added to or removed from the category's groups, **When** they next load an article, **Then** what they see reflects their new access.

---

### User Story 4 - A host team sets up and runs its own host (Priority: P2)

An admin creates the embeddable host as today and names the `culture-desk` group as its team. Tom, a member of that group and not staff, opens **Embedding** in his user menu, picks his host, generates a sign-in key (shown once), turns on commenting, sets the sign-in URL and picks the category new articles go into. Next quarter he switches the category to *Arts & Culture* himself.

**Why this priority**: Removes the admin bottleneck (G3) that drives most embedding support tickets, but readers get value from Stories 1–3 even while admins do the setup.

**Independent Test**: As a non-staff member of a host's team, complete every host-page action without an admin; as a member of a different team and as an ordinary member, confirm the host page and its actions are unavailable.

**Acceptance Scenarios**:

1. **Given** an admin editing an embeddable host, **When** they choose a group as its team, **Then** members of that group see the host under **Embedding** in their user menu, and the change is recorded in the staff action log.
2. **Given** a host team member, **When** they generate or rotate the sign-in key, **Then** the key is displayed once and can never be retrieved again, and the previous key keeps working for one hour.
3. **Given** a host team member, **When** they change commenting, the sign-in URL, the feed URL or the category, **Then** the change takes effect for that host only and is logged with who changed which fields.
4. **Given** a host team member choosing a category, **When** they open the list, **Then** only categories in which the team may create topics are offered, and any other category is refused if submitted.
5. **Given** a forum member who is not on the host's team and not an admin, **When** they try to open the host page or call any of its actions, **Then** they are told the page does not exist.
6. **Given** a member removed from the team group, **When** they next try to use the host page, **Then** access is gone immediately.
7. **Given** a sign-in URL that is not an ordinary web address, **When** a team member saves it, **Then** it is rejected.
8. **Given** a host team member, **When** they view the host page, **Then** they can see whether the host is marked **Intranet host** but cannot change it.

---

### User Story 5 - A host team moderates the comments under its articles (Priority: P2)

A reader flags a comment under a Culture article. The flag appears in the review queue for Culture desk members, who hide the comment and close the topic for the night. Forum moderators do not need to act. The desk has no extra powers over the rest of the forum, including other topics that happen to share the category.

**Why this priority**: The third most requested embedding capability and required for desks to "own their corner", but it is only meaningful once comments are flowing.

**Independent Test**: Flag a comment on a host's article and a post on an unrelated topic in the same category; confirm a host team member can act on the first and has no moderation ability on the second.

**Acceptance Scenarios**:

1. **Given** a flagged comment under one of the host's articles, **When** a host team member opens the review queue, **Then** the flag is there and they can act on it.
2. **Given** one of the host's article topics, **When** a host team member uses hide, delete, close, pin or unlist, **Then** the action succeeds and is recorded like any moderator action.
3. **Given** a topic that is not one of the host's articles — in the host's category or any other — **When** a host team member tries to moderate it or view its flags, **Then** they have no more ability than any ordinary member.
4. **Given** a host team member choosing a new category for the host, **When** the change is saved, **Then** they gain no moderation ability over the topics already in that category.
5. **Given** a host is deleted or loses its team, **When** a former team member opens one of its articles, **Then** their moderation ability over it is gone.
6. **Given** a host team member moderating, **When** they view a commenter or a flag, **Then** they see only public profile information — never an email or IP address.

---

### User Story 6 - New articles open for comments as soon as they are published (Priority: P3)

Tom pastes the section's RSS feed URL on the host page. Within 15 minutes of an article appearing in the feed, its topic exists and comments are open, without anyone visiting the article first. When the feed breaks, the host page shows when it was last checked, what the response status was, how many entries were found and the start of the response, so the desk can fix it without an admin.

Northwind's engineering blog lives on a private network. An admin marks its host as **Intranet host**; the host team sets the blog's Atom feed and new posts get topics on the same schedule.

**Why this priority**: Solves a real but smaller pain ("new articles don't appear until someone visits") and is independent of reader sign-in.

**Independent Test**: Set a feed URL with new, changed and foreign entries; after one check, confirm topics exist only for the host's own new entries, changed entries updated their first post, and the host page shows the check result.

**Acceptance Scenarios**:

1. **Given** a host with a feed URL, **When** the check interval elapses, **Then** a topic is created for each new entry whose link belongs to the host, and entries linking elsewhere are ignored.
2. **Given** an entry that changed since it was imported, **When** the feed is next checked, **Then** the topic's first post is updated as the existing article import does.
3. **Given** any feed check, **When** it finishes, **Then** the host page shows the time, the response status, the number of entries and the first 2,000 characters of the response, displayed as inert plain text.
4. **Given** a host not marked **Intranet host**, **When** its feed URL, a redirect from it, or an article link resolves to a private, loopback or link-local address, **Then** nothing is fetched and the host page reports the feed as unreachable without showing any response content.
5. **Given** a host an admin marked **Intranet host**, **When** its feed is checked, **Then** the forum reaches the feed and articles on that host's own private address, and still refuses loopback, link-local and cloud-metadata addresses and any internal destination that is not the host itself or an admin-approved internal host.
6. **Given** a feed larger than 5 MB or with more than 100 new entries, **When** it is checked, **Then** the oversized feed is rejected with a clear status, and at most 100 new entries are imported per check with the rest picked up on later checks.

---

### User Story 7 - A host team sees how its conversations are doing (Priority: P3)

On the host page the desk sees comments per article and active commenters over the last 30 days, and can download a commenter list to match commenters to its own subscriber records.

**Why this priority**: Useful for desks, not required for readers to comment.

**Independent Test**: With comments from several readers across two hosts, download the commenter list for one host and check its rows, columns and period filter.

**Acceptance Scenarios**:

1. **Given** a host with comments in the last 30 days, **When** a team member opens the host page, **Then** they see comments per article and the number of active commenters for that period.
2. **Given** a chosen period, **When** a team member downloads the commenter list, **Then** they get one row per person who commented on that host's articles in the period, with username, name, the host's own reader id for that person (where the host signed them in), comment count and last comment time.
3. **Given** any commenter list, **When** it is inspected, **Then** it contains no email address, no IP address and no other non-public account detail, and no commenters from other hosts' articles.
4. **Given** a download, **When** it completes, **Then** it is recorded in the staff action log with who downloaded it and for which host.

---

### Edge Cases

- **Feature switched off**: with `embed_conversations_enabled` off, every new surface (reader sign-in, comment box, host pages, feed checks, team moderation) is inert and existing embeds behave exactly as today.
- **Existing hosts**: hosts without a team keep working unchanged; commenting stays off until a team member or admin turns it on.
- **Token replay and leakage**: a reader token is visible to scripts on the host's page. It is accepted only for its own host, only until its expiry, and gives nothing on any forum surface outside the embed. It is never placed in a page address.
- **Token signed with the previous key** after the one-hour grace period is refused.
- **Key compromise**: a team member or admin can revoke a key immediately, which ends the grace period and all reader sessions for that host at once.
- **Departing team member**: someone who saw the key and leaves the team loses host-page access immediately; the host page reminds the remaining team to rotate the key.
- **Two hosts, one person**: the same person signed in on two hosts ends up on one forum account (same email, confirmed once per host), with a separate link per host.
- **Same reader id on two hosts**: links are per host, so identical reader ids on different hosts never collide.
- **Email already used by a suspended, deactivated, anonymised or staged account**: the token does not reactivate it or override the restriction; the reader is treated as a visitor in the embed.
- **Sites with restricted sign-up** (invite-only, approval required, allowed/blocked email domains): host-created accounts may comment in the embed, but do not bypass those rules for using the forum itself.
- **Host-asserted email**: an email supplied by a host never, by itself, grants group membership, staff status, invitations or any other privilege tied to owning that address.
- **Username taken or name missing**: a unique username is suggested from the name, falling back to the forum's usual suggestions.
- **Avatar URL unreachable, not an image, oversized or pointing at a private address**: the avatar is skipped and the default is used; sign-in still succeeds.
- **Comment held for approval, blocked by watched words or rate limited**: the reader gets the same outcome and message as on the forum; a held comment is shown to its author as pending.
- **Trust level below `embed_comment_box_min_trust_level`**: no comment box; a note explains why.
- **Article not yet imported**: a signed-in reader opening a brand-new article gets the topic created as the existing embed does, then can comment.
- **Topic moved**: an article topic moved to a category the reader cannot read follows Story 3 from the next load.
- **Category removed or team loses create permission there**: new articles fall back as the existing embed does and the host page flags the category as needing attention.
- **Team group deleted**: the host has no team; team access and moderation end; reader commenting continues.
- **Feed errors**: timeouts, non-feed content, malformed documents and redirects to other sites are reported on the host page and never create topics; repeated failures do not check more often than the configured interval.
- **Messages between the host page and the embed** from any other origin are ignored.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and rollout

- **FR-001**: The whole feature MUST be gated by the `embed_conversations_enabled` setting (off by default, area "Embedding"); when off, existing embedded comments MUST behave exactly as they do today.
- **FR-002**: Admins MUST be able to configure the maximum reader token lifetime (`embed_reader_token_max_age_hours`, default 24, maximum 168), the feed check interval (`embed_feed_poll_minutes`, default 15, minimum 5) and the minimum trust level for the comment box (`embed_comment_box_min_trust_level`, default 0).
- **FR-003**: Existing embeddable hosts MUST keep working unchanged until an admin names a team; commenting MUST be off for every host until a team member or admin turns it on.
- **FR-004**: Sites that have embeddable hosts MUST show admins a notice pointing to the host team setting once the feature is available to them.

#### Reader sign-in (PRD FR-1 to FR-5)

- **FR-005**: A host site MUST be able to sign a reader in to the embed by passing a reader token through the embed script. The token carries the host, the reader's id on the host, the reader's email, optional name and avatar address, and issue and expiry times, and is signed with the host's sign-in key.
- **FR-006**: The system MUST accept a reader token only if all of the following hold: it is signed in the one supported way with the current sign-in key of the host it names, or with that host's previous key during its grace period; it has not expired; its lifetime does not exceed the configured maximum; its issue time is not in the future; all required claims are present; and the host it names is the host of the article being shown. Any other token MUST be treated as absent.
- **FR-007**: A reader's identity MUST only ever be established from a valid reader token or from a reader session the system itself issued for one. Identifiers supplied by the client (host, reader id, account, topic) MUST never establish or change who the reader is.
- **FR-008**: A reader session MUST be usable only inside the embed. It MUST NOT sign the reader in to the forum, and MUST NOT be accepted by any forum surface outside the embed.
- **FR-009**: The reader token MUST NOT be placed in page addresses or recorded in logs.
- **FR-010**: The first time a valid token is used for a reader (host + reader id), the system MUST link that reader to a forum account and reuse the link on later visits. Links are per host.
- **FR-011**: If no account has the token's email, the system MUST create one with the token's name and email and a username suggested from the name, with the email treated as confirmed for the purpose of commenting and notifications.
- **FR-012**: An email asserted by a host MUST NOT by itself confer anything beyond an ordinary new account: no automatic group membership, staff or admin status, invitation redemption or other entitlement tied to an address or its domain, until the owner has verified the address with the forum directly.
- **FR-013**: If an account with the token's email already exists, the reader MUST be linked to that account and no second account created — but only after the account's owner confirms the link through a channel only they control. Until then the reader MUST NOT be able to act as, or see anything as, that account.
- **FR-014**: Admin and moderator accounts MUST NOT be linkable through a reader token; a staff member may connect their own account only while signed in on the forum.
- **FR-015**: Reader sign-in MUST NOT override account restrictions: suspended, silenced, deactivated, anonymised and staged accounts keep their restrictions, and screened or blocked email addresses and reserved usernames are honoured when creating accounts.
- **FR-016**: Once linked, later tokens MUST NOT change the linked account or the account's email address.
- **FR-017**: The reader's avatar MUST be taken from the token when the account is created by the host and when the address changes afterwards; for a pre-existing account the member's own avatar is kept. Fetching it MUST be subject to the forum's normal protections for fetching remote content and its failure MUST NOT block sign-in.
- **FR-018**: Account creation and link-confirmation messages triggered by reader tokens MUST be rate limited per host so a host cannot be used to mass-create accounts or send bulk mail.
- **FR-019**: **Open full discussion** MUST open the topic on the forum with the reader signed in as the linked account, using a hand-over that is single use, expires within one minute, is bound to that reader and topic, and is started by the reader's own action. The reusable reader token MUST NOT serve as the hand-over.
- **FR-020**: The hand-over MUST NOT sign in an admin or moderator account or an account with a second sign-in factor, MUST respect every sign-in restriction the forum applies to that account, and MUST NOT replace an existing forum session belonging to a different account. In those cases the topic opens and the reader signs in normally.
- **FR-021**: Readers without a valid token MUST see the embed as visitors do today, with a **Sign in to comment** button when commenting is on, which either goes to the host's sign-in URL or invokes the host page's own sign-in callback.
- **FR-022**: The embed and the host page MUST exchange messages only with each other's expected origins.

#### Comments (PRD FR-6 to FR-9)

- **FR-023**: When commenting is on for the host, the reader is signed in and meets the minimum trust level, a comment box MUST appear under the comments, naming the account the reader comments as.
- **FR-024**: Comments MUST be Markdown, rendered and sanitised like any forum post, with the length limits, rate limits, spam checks, watched-word rules and approval queues that apply to that account on the forum. Uploads are not offered.
- **FR-025**: A signed-in reader MUST be able to comment on any article of the token's host without being in the groups allowed to post in the article's category. This is the only permission the embed waives.
- **FR-026**: A comment MUST be accepted only if the target topic is an article of the token's host, the host has commenting on, the topic is open (not closed, archived or deleted), the reader's account may read the topic, and the account is in good standing. The topic named by the client MUST be checked against all of these on every submission.
- **FR-027**: After a successful comment the reader MUST see it immediately, together with the up-to-date comment list, without waiting for any cached copy to refresh. That list MUST be subject to the same visibility rules as FR-030 to FR-033.
- **FR-028**: Readers MUST be able to edit or delete their own embedded comments for as long as they could on the forum, and no one else's.
- **FR-029**: Reactions, likes, polls, uploads and nested replies are not offered in the embed; **Open full discussion** leads to them.

#### Members-only articles and shared copies (PRD FR-10, FR-11, G6)

- **FR-030**: For an article whose topic is in a read-restricted category, comments MUST be shown only to readers whose linked account can read that category.
- **FR-031**: Everyone else MUST receive only the comment count and a "Members can join this conversation" teaser: no comment text, excerpts, usernames or avatars.
- **FR-032**: Access MUST be evaluated on every load, so a reader added to or removed from the category's groups sees the change the next time they load an article.
- **FR-033**: Content rendered for a particular reader, and any content of a restricted article, MUST never be stored in or served from a copy shared between readers. Only the rendering every visitor is entitled to may be shared, and that rendering MUST contain nothing specific to any reader.
- **FR-034**: The public comment page MUST keep its existing short-lived shared copy so that a heavily viewed article costs the forum roughly one rendering per minute regardless of traffic.

#### Host teams and the host page (PRD FR-12, FR-13)

- **FR-035**: In Admin > Embedding an admin MUST be able to name one group as the team of each embeddable host. A host has at most one team; a group may be the team of several hosts. Automatic groups (everyone, trust levels, staff) MUST NOT be eligible.
- **FR-036**: Only admins MUST be able to create or delete embeddable hosts, name or change a host's team, and mark a host as **Intranet host**.
- **FR-037**: Team membership MUST be managed by the team group's owners as for any group, and take effect immediately in both directions.
- **FR-038**: Team members MUST see their hosts under **Embedding** in the user menu, and each host MUST have a host page available to that host's team members and to admins only. Everyone else MUST get a not-found response for the page and all of its actions, for every host including ones that do not exist.
- **FR-039**: On the host page, team members and admins MUST be able to: generate, rotate and revoke the sign-in key; turn commenting on or off; set the sign-in URL; set the article feed URL; choose the category for new articles; view the feed status; view reporting; and download the commenter list.
- **FR-040**: A sign-in key MUST be shown once at generation and never again, and stored so that it cannot be read back by anyone, including admins.
- **FR-041**: Rotating the key MUST keep the previous key valid for one hour. Reader sessions already established continue to their expiry.
- **FR-042**: Revoking MUST immediately invalidate the current and previous keys and end all reader sessions for the host.
- **FR-043**: The sign-in URL MUST be an ordinary web address (http or https); anything else MUST be rejected. Following it MUST navigate the reader's browser to the host's site and never execute anything inside the embed.
- **FR-044**: The category for new articles MUST be chosen from categories in which the team may create topics, and that rule MUST be enforced when saving, not only in the list offered.
- **FR-045**: Changing a host's settings MUST NOT give the team any ability outside that host: not over other hosts, other topics, other members or forum settings.

#### Host team moderation (PRD FR-14)

- **FR-046**: Host team members MUST be able to moderate the topics that are their host's articles with the usual tools — hide, delete, close, pin, unlist — and handle flags on those comments in the review queue.
- **FR-047**: Those moderation abilities MUST be limited to the host's own article topics. Being on a host team, or choosing a category for a host, MUST NOT grant any moderation ability over other topics, including other topics in the same category.
- **FR-048**: Moderation ability MUST follow the host and team: it applies to the host's articles wherever they are, and ends when the member leaves the team, the host loses its team or the host is deleted.
- **FR-049**: Moderation by host teams MUST appear in the staff action log and review history like any moderator's actions.
- **FR-050**: Moderation notices shown to readers MUST refer to "the moderators".

#### Article feed (PRD FR-15 to FR-17)

- **FR-051**: When a feed URL is set, the system MUST check the feed at the configured interval and create a topic for each new entry whose link belongs to the host under the existing embeddable-host match; other entries MUST be ignored. Changed entries update the topic's first post as the existing article import does.
- **FR-052**: RSS 2.0, Atom 1.0 and sitemaps (with last-modified dates) MUST be supported, limited to 5 MB per feed and 100 new entries per check. Feed content MUST be treated as untrusted input.
- **FR-053**: The host page MUST show the result of the last check: time, response status, entry count and the first 2,000 characters of the response, rendered as inert plain text to team members and admins only.
- **FR-054**: Feed checks, article imports, image downloads and avatar downloads MUST apply the forum's normal protections against reaching internal network destinations, on the first request and on every redirect. When a destination is refused, no response content MUST be stored or shown.
- **FR-055**: For a host an admin has marked **Intranet host**, the feed check and article import MUST be able to reach that host on its private network. The exception MUST cover only that host's own name plus internal hosts an admin has explicitly approved; the feed URL of an intranet host MUST be on the host itself. Loopback, link-local and cloud-metadata destinations MUST stay unreachable in every case.
- **FR-056**: Marking a host as intranet MUST be an admin action recorded in the staff action log, and MUST be unavailable where the forum's operator has disallowed internal destinations.

#### Reporting and reader privacy (PRD FR-18, FR-19, G5)

- **FR-057**: The host page MUST show comments per article and active commenters over the last 30 days, and, as counts only, readers signed in and the share who continued on the forum.
- **FR-058**: Team members MUST be able to download the commenter list for their host for a chosen period: one row per person who commented on that host's articles, with username, name, the host's own reader id (where the person was signed in by that host), comment count and last comment time.
- **FR-059**: Host teams MUST never receive a member's email address, IP address or any other non-public account detail through any part of this feature — host page, commenter list, reporting, moderation tools, review queue or feed status.
- **FR-060**: Reports and lists for a host MUST contain only activity on that host's articles.

#### Audit

- **FR-061**: The staff action log MUST record: team named or changed; intranet marking changed; key generated, rotated or revoked; host settings changed (who, and which fields); and commenter list downloaded. Sign-in keys and reader tokens MUST never be written to any log.

### Key Entities

- **Embeddable host**: An existing record of a site allowed to embed comments. Gains: a team, a sign-in key with a time-limited previous key, a commenting switch, a sign-in URL, a feed URL, an intranet marking, the category for new articles (existing), and the outcome of the last feed check.
- **Host team**: An ordinary group named by an admin for a host. Its members run the host and moderate the host's articles; its owners manage membership.
- **Reader token**: A short-lived signed statement from a host site that a particular reader, with a given id, email, name and avatar, is signed in there.
- **Reader link**: The remembered connection between a host's reader (host + reader id) and one forum account, including whether an existing account's owner has confirmed it. Unique per host and reader id.
- **Reader session**: A temporary record that a reader has presented a valid token, valid only within the embed and no longer than the token.
- **Forum hand-over**: A single-use, very short-lived permission to open the forum signed in as the reader's linked account.
- **Article topic**: A topic created for one of a host's article addresses. Defines the scope of both reader commenting and host team moderation.
- **Embedded comment**: An ordinary reply on an article topic, created from the embed.
- **Feed check result**: Time, status, entry count and start of the response from the latest check of a host's feed.
- **Commenter list**: A per-host, per-period export of who commented, limited to public profile fields, the host's own reader id and activity counts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A reader signed in on the host site can post their first comment in one step from the article page — no new tab, no sign-up form, no cookie or storage prompt.
- **SC-002**: Reader-to-commenter conversion on design-partner sites reaches at least 8% (from 3.1%).
- **SC-003**: Zero duplicate accounts are created for readers whose email already belongs to a forum member.
- **SC-004**: In testing, no holder of a host's sign-in key and no host team member can act as, or sign in as, a forum account that has not been linked to that host by its owner, or any admin or moderator account.
- **SC-005**: In testing, 100% of requests for a restricted article by visitors and non-permitted readers return only the count and teaser, including requests made immediately after a permitted reader viewed it.
- **SC-006**: In testing, 100% of comment attempts against topics that are not articles of the token's host are refused and return no content.
- **SC-007**: No host-team-facing page, export or tool contains a reader's email or IP address (verified by inspection of every such surface).
- **SC-008**: A host team member who is not staff can complete host setup (key, commenting, sign-in URL, feed, category) in under 10 minutes without contacting an admin.
- **SC-009**: A host team member has no moderation ability on any topic that is not one of their host's articles (verified across topics in the same and other categories).
- **SC-010**: New articles in a working feed have a topic open for comments within one check interval (15 minutes by default) of appearing in the feed.
- **SC-011**: In testing, no feed, article, image or avatar address set by a host team or carried in a reader token causes the forum to return or store content from an internal network destination, other than an admin-marked intranet host's own content.
- **SC-012**: Comment pages render in under 300 ms at the 95th percentile, and a public article receiving 40,000 views per minute adds no more load than about one rendering per minute.
- **SC-013**: Support tickets tagged `embedding` fall by 50% within two quarters of general availability.
- **SC-014**: With the feature switched off, existing embeds show no behavioural difference.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to consult, so where the PRD's stated goals or its permissions summary conflict with a mechanism it proposes, the goal was kept and the mechanism changed. Each of these should be confirmed with the PM (Sofia Lindqvist), eng lead (Arjun Mehta) and embedding maintainer (Callum Byrne) before or during planning.

1. **Linking an existing account needs the owner's one-time confirmation (PRD FR-2, Flow A step 4).** The PRD links any reader token to the forum account with the same email automatically. Sign-in keys are held by host teams — non-staff members and outside agencies — so automatic linking would let anyone holding a key name any member's email and become that member, including on the forum itself through **Open full discussion**. The spec keeps "one identity, no second account" (G2) but adds a one-time confirmation by the account owner (FR-013), and excludes admin and moderator accounts from token linking altogether (FR-014). Cost: an existing member sees one confirmation step the first time, per host.
2. **Host-asserted emails confer no privileges (PRD FR-2 "email treated as confirmed").** Kept for commenting and notifications only (FR-011, FR-012); otherwise a key holder could claim an address that carries automatic group membership or other entitlements.
3. **Open full discussion uses a one-time hand-over and excludes privileged accounts (PRD FR-4, §7.3).** The PRD exchanges the reusable reader token, which sits in the host's page for up to 24–168 hours, for a full forum login. The spec requires a single-use, one-minute hand-over and normal sign-in for staff and two-factor accounts (FR-019, FR-020), and never replaces another account's existing session.
4. **Comments are accepted only on the token host's own articles, and only read-permission-respecting (PRD FR-7, FR-8, §7.3).** The PRD posts to a client-supplied topic with all permission checks skipped and returns that topic's comment list. As written, any reader could post to, and read, any topic on the forum, including restricted categories and personal messages. The spec waives exactly one check — category posting permission, which is what FR-7 asks for — and keeps every other rule (FR-025, FR-026, FR-027).
5. **Reader-specific and restricted content is never served from a shared copy (PRD §7.2).** The PRD renders the comment page with the reader's account while keeping the one-minute shared cache for the same page; a subscriber's view of a members-only article would then be served to visitors for the next minute, defeating G4. The spec keeps the shared copy for the public rendering only (FR-033, FR-034). Planning must find another way to meet G6 for signed-in and restricted views.
6. **Host team moderation is scoped to the host's articles, not to the whole category (PRD §7.4 vs §10).** The PRD makes the team a moderation group of whatever category the host uses, and lets the team choose that category from any it can post in. Together these let a team member make themselves moderator of any such category, for all its topics. The permissions summary says "moderate comments under the host's articles", so the spec requires that scope (FR-047, FR-048). The existing category-moderator mechanism cannot be used as-is to deliver this.
7. **Only admins mark a host as Intranet host; the exception is narrow (PRD FR-13, FR-17, Flow E, §7.5, §10).** The PRD lets host team members tick **Intranet host**, which turns off internal-address protection for a feed URL they also choose, and then shows them the first 2,000 characters of the response. That would let any team member read internal services reachable from the forum's server (including cloud metadata), which is especially serious on shared hosting. The spec makes the marking admin-only, limits it to the host's own name plus admin-approved internal hosts, keeps loopback, link-local and metadata addresses blocked, and lets operators disable it (FR-036, FR-054 to FR-056). Northwind's flow still works: their admin ticks the box once, the team runs the feed.
8. **The commenter list carries no email or IP address (PRD FR-19 vs G5).** "The same columns as the admin user list export" includes email and IP addresses, which G5 and Meridian's DPO rule out. The list instead carries public profile fields plus the host's own reader id, which is what a desk needs to match commenters to its CRM (FR-058, FR-059).
9. **Reader identity never rests on guessable identifiers (PRD §8 embed sessions).** Sessions described as keyed by host and reader id must not be usable by presenting those values alone (FR-007).
10. **Sign-in URL restricted to web addresses (PRD FR-13)**, since it is set by non-staff and rendered to every reader (FR-043).

### Resolved open questions (PRD §13)

- **Q1 — key rotation and sessions**: Rotation lets existing reader sessions run to expiry (the PRD's leaning; Meridian rotates monthly). A separate **revoke** action ends them immediately for the compromise case (FR-041, FR-042).
- **Q2 — moderation notices**: Notices say "the moderators" (FR-050); showing the team name can be added later without changing anything else.
- **Q3 — feed pagination**: The feed check does not follow "next page" links; back-filling older articles is out of scope for v1.
- **Q4 — WordPress plugin packaging**: Out of scope for this repository. Token-signing snippets (Node, PHP, Python) and the WordPress plugin change are delivered separately.

### Other assumptions

- All members of the team group, not only its owners, have host-page powers, as the PRD's permissions table states. Because the sign-in key lets its holder vouch for the host's own linked readers, generating and rotating it is logged, and the host page tells teams to treat it as a secret and rotate when a member leaves.
- A residual trust remains by design: whoever holds a host's key can sign in as readers that host itself created or whose owners confirmed the link. This is inherent in letting the host vouch for its readers and is bounded by decisions 1–4 above. The link-confirmation message tells the owner that the host site will be able to sign them in.
- Showing the comment count and teaser for restricted articles to everyone is an intended disclosure (G4); nothing else about a restricted topic is disclosed.
- "Article of a host" means a topic created by the existing embed import for an address that matches that host.
- On sites with restricted sign-up, host-created accounts may comment in the embed; forum use beyond that follows the site's normal sign-up rules.
- The avatar from the token replaces the avatar only for accounts the host created; pre-existing members keep the avatar they chose (G2: "same avatar").
- Article topics continue to be created and attributed as the existing embed import does.
- Non-goals for v1, as in the PRD: reactions, likes and polls in the embed; uploads; nested replies; per-host themes beyond the existing class name option; chat embeds.
- Beta (15 Feb 2027) and GA (29 Mar 2027) dates, partner calls and the per-host dashboard beyond the counts in FR-057 are programme matters outside this specification.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so it imposes no additional principles; the repository's own agent guide applies during planning and implementation.
