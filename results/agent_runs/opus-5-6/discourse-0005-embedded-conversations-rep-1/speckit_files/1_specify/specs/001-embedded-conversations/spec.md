# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments (v1.2, approved for build)". References such as "PRD FR-7" or "PRD §7.4" point to that document. FR numbers without "PRD" are this specification's own.

> **Read first**: this specification changes the PRD in eight places where the PRD contradicts its own goals or would give a host team power over accounts, comments or networks outside its host. They are listed in [Departures from the PRD](#departures-from-the-prd). Where the two documents differ, this one applies.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comment under the article (Priority: P1)

A reader who is signed in on the host site (a newspaper, a company blog, a course platform) opens an article, sees the comments with a comment box beneath them, and comments without leaving the page, signing up again or answering a cookie prompt.

**Why this priority**: This is the core of the feature. Only 3.1% of readers who click through to the forum go on to post.

**Independent Test**: With one host that has a sign-in key and commenting on, open an article with a valid reader token for a new reader, post a comment, and see it in the embed and on the forum topic.

**Acceptance Scenarios**:

1. **Given** commenting is on and the page passes a valid reader token for a reader with no forum account, **When** the embed loads, **Then** an account is created and linked, and a comment box shows "Commenting as **username**".
2. **Given** a signed-in reader, **When** they submit a comment, **Then** the refreshed list, including their comment, appears immediately in the same page, and the comment is on the forum topic under the same account.
3. **Given** a category in which the reader may read but not create posts, **When** they comment under an article of their own host, **Then** the comment is accepted.
4. **Given** a visitor with no reader token, **When** they open the article, **Then** they see the comments as today plus **Sign in to comment**, which leads to the host's sign-in page or triggers the page's own sign-in dialog.
5. **Given** a token that is expired, altered, signed with another host's key, or issued for too long a lifetime, **When** the embed loads, **Then** the reader is treated as a visitor and no account or link is created.
6. **Given** a reader signed in through host A, **When** a comment is submitted for a topic that is not an article of host A, **Then** it is refused, nothing is posted, and nothing about that topic is revealed.
7. **Given** a closed, archived or deleted topic, or a silenced or suspended reader, **When** a comment is submitted, **Then** it is refused as it would be on the forum.
8. **Given** a reader who commented through the embed, **When** they edit or delete that comment there, **Then** it succeeds for as long as the forum would allow it.

---

### User Story 2 - Keep one forum identity (Priority: P1)

A reader who already has a forum account comments from the embed as that account, with the same username, avatar, badges and trust level. They approve the connection once per host, so nobody who holds a host's key can take over their account.

**Why this priority**: Publishers and course platforms require that existing members do not get a second account. A host's key is held by people who are not forum staff, so the link must be safe before any host goes live.

**Independent Test**: With an existing forum account, open an article using a token carrying that account's email, approve the connection, and comment as the existing account. Repeat without approving and confirm the account is untouched.

**Acceptance Scenarios**:

1. **Given** a token whose email belongs to an existing account not yet linked to this host, **When** the embed loads, **Then** the reader is asked to connect their forum account, does not act as that account, and no second account is created.
2. **Given** that prompt, **When** the account holder approves on the forum, either while signed in to that account or through a one-time link sent to its email, **Then** the link is remembered and later visits through that host need no further approval.
3. **Given** a host key holder issues a token with another member's email, **When** that member does not approve, **Then** the key holder cannot post or read as them and is not shown their username or profile.
4. **Given** a token whose email belongs to an admin or moderator, **When** the embed loads, **Then** no link is offered or made, and the reader can only continue on the forum by its normal sign-in.
5. **Given** a linked reader, **When** they remove the connection in their forum preferences, **Then** the host can no longer act for that account until its holder approves again.
6. **Given** a linked reader whose token later carries a different email, **When** the embed loads, **Then** the same account is used and its forum email is unchanged.

---

### User Story 3 - Members-only comments stay members-only (Priority: P1)

Comments on an article in a read-restricted category are shown only to readers whose forum account can read that category. Everyone else sees the comment count and "Members can join this conversation".

**Why this priority**: Showing members' comments to the public is a breach, not a defect. It must hold from the first release.

**Independent Test**: Load a restricted article alternately as a member, a visitor and a non-member, in every order and within the same minute, and compare what each receives.

**Acceptance Scenarios**:

1. **Given** a restricted article with 40 comments, **When** a linked reader who can read the category opens it, **Then** they see the comments and the comment box.
2. **Given** the same article, **When** a visitor or a reader who cannot read the category opens it, **Then** they receive only the count and the teaser: no text, authors, avatars or topic title, and no comment box.
3. **Given** a member has just loaded the article, **When** a visitor loads the same address moments later, **Then** the visitor receives the teaser, and the reverse order also gives each the correct view.
4. **Given** a reader is removed from the category's group, **When** they next load the article or submit a comment, **Then** they get the teaser and the comment is refused.
5. **Given** a reader linked through host A who can read a restricted category, **When** host A's token is used to request a restricted article of host B, **Then** the comments are not returned.

---

### User Story 4 - A host team sets up its own host (Priority: P2)

An admin names a group as the team of an embeddable host. Its members then manage the sign-in key, commenting, sign-in address, article feed and category from the host page, without asking an admin.

**Why this priority**: Fourteen desks currently queue behind two admins. Stories 1–3 can be demonstrated with an admin configuring the host, so this follows them.

**Independent Test**: As a non-staff member of a team group, configure a host end to end, then confirm that another host's page is inaccessible.

**Acceptance Scenarios**:

1. **Given** an admin has named a team, **When** a member opens the user menu, **Then** **Embedding** lists exactly the hosts their groups run.
2. **Given** the host page, **When** a member generates or rotates the key, **Then** the new key is shown once, and on ordinary rotation the previous key works for one more hour.
3. **Given** a key has leaked, **When** a member chooses to revoke it immediately, **Then** tokens signed with it, and embed sessions started from it, stop working at once.
4. **Given** a member chooses a category, **When** they save, **Then** only categories in which the team's group may create topics are accepted, new articles go there, and existing topics stay where they are.
5. **Given** a person outside the team and not an admin, **When** they request the host page or any of its actions, **Then** access is refused.
6. **Given** an admin removes or replaces the team, **When** the change is saved, **Then** former members lose access and moderation rights immediately and the existing keys stop working.

---

### User Story 5 - A host team moderates its comments (Priority: P2)

Host team members see flags on comments under their host's articles in the review queue, and can hide, delete, close, pin and unlist there. Their authority covers those articles only.

**Why this priority**: Opening comments without local moderation would shift work to the forum's moderators.

**Independent Test**: Put an article topic and an ordinary topic in the same category, flag a post in each, and confirm that a team member can see and act on only the first.

**Acceptance Scenarios**:

1. **Given** a flagged comment under a Culture article, **When** a Culture desk member opens the review queue, **Then** they can handle the flag, hide the comment and close the topic.
2. **Given** two hosts with different teams sharing a category, **When** comments are flagged under both, **Then** each team sees and acts on only its own.
3. **Given** a team changes its host's category, **When** the change is saved, **Then** it gains no rights over other topics in the new category and keeps its rights over its existing articles.
4. **Given** a team member moderating, **When** they view a commenter or review item, **Then** no email or IP address is shown.
5. **Given** a category that already has its own moderation groups, **When** a host team is added, changed or removed, **Then** those groups are unaffected.

---

### User Story 6 - New articles open for comments automatically (Priority: P2)

The host team sets a feed address and new articles get topics soon after publication, without waiting for a first visit. The host page explains what happened at the last check.

**Why this priority**: It removes a frequent source of support tickets, but commenting works without it because topics are still created on first visit.

**Independent Test**: Point a host at a feed with new, changed, foreign and malformed entries and check the resulting topics and the displayed status.

**Acceptance Scenarios**:

1. **Given** a valid RSS, Atom or sitemap feed, **When** it is next checked, **Then** each new entry belonging to this host gets one topic in the host's category.
2. **Given** an entry whose content changed, **When** the feed is checked, **Then** the existing topic's first post is updated and no second topic appears.
3. **Given** an entry linking to an article of another host, even one also configured on this forum, **When** the feed is checked, **Then** it is ignored.
4. **Given** a failed check, **When** a team member opens the host page, **Then** they see the time, status, number of entries and the first 2,000 characters of the response, displayed as plain text.
5. **Given** a feed address on a public host that leads or redirects to a private network address, **When** it is checked, **Then** the forum does not contact that address and the check is shown as failed.

---

### User Story 7 - Continue on the forum (Priority: P3)

A reader clicks **Open full discussion** and arrives at the topic on the forum, signed in as the account they comment with.

**Why this priority**: It serves readers who want reactions or longer discussion. Commenting delivers its value without it.

**Independent Test**: Click through in a browser with no forum session, complete the email confirmation, land signed in on the topic, then repeat and confirm there is no further step.

**Acceptance Scenarios**:

1. **Given** a browser already signed in to the forum as the linked account, **When** the reader clicks **Open full discussion**, **Then** the topic opens and they are signed in with no extra step.
2. **Given** a browser with no forum session, **When** they click it, **Then** the topic opens on the forum with a prompt to confirm by a one-time email or the forum's usual sign-in, after which they return to the topic signed in.
3. **Given** someone holding only a reader token or the host's key, **When** they attempt to continue as a reader, **Then** they get no forum session.
4. **Given** a browser signed in to the forum as a different account, **When** the reader clicks it, **Then** that session is not replaced silently; the reader is told which account is active.

---

### User Story 8 - An intranet blog (Priority: P3)

An admin of a self-hosted forum marks a host as an intranet host. The forum can then read that blog's feed, articles and images on the private network.

**Why this priority**: Essential to one design partner and to self-hosted intranets, but not to most sites.

**Independent Test**: Mark a host that resolves to a private address, confirm its articles are imported, and confirm that other private addresses remain unreachable.

**Acceptance Scenarios**:

1. **Given** an admin has marked the host, **When** its team sets a feed address on that host, **Then** new posts and their images are imported within 15 minutes by default.
2. **Given** a non-admin team member, **When** they view the host page, **Then** the intranet status is visible but cannot be changed by them through any route.
3. **Given** an intranet host, **When** its feed, article, image or a redirect points to a different private host, or to the forum server itself or its infrastructure's metadata address, **Then** it is not contacted.
4. **Given** managed hosting where the operator has not allowed private-network access, **When** an admin tries to mark a host as intranet, **Then** the option is unavailable.

---

### User Story 9 - See who takes part (Priority: P3)

Host teams see comments per article and active commenters, and can download a commenter list matching their own reader records without receiving members' contact details.

**Why this priority**: Useful once conversations exist; nothing else depends on it.

**Independent Test**: Download the list for a host with new, pre-existing and forum-only commenters, and inspect every column.

**Acceptance Scenarios**:

1. **Given** comments in the last 30 days, **When** a team member opens the host page, **Then** they see comments per article and the number of active commenters.
2. **Given** a chosen period, **When** they download the list, **Then** it has one row per commenter with only the columns in FR-053.
3. **Given** a commenter who joined the discussion only on the forum, **When** the list is downloaded, **Then** their host reader id is blank.
4. **Given** a display name beginning with a spreadsheet formula character, **When** the file is opened in a spreadsheet, **Then** it is shown as text.

### Edge Cases

- **The article has no topic yet**: the embed shows its loading state as today and the comment box appears once the topic exists.
- **Two first visits at once** by the same reader: one account and one link result.
- **Several host entries share a hostname** with different allowed paths: an article belongs to the entry that matches its full address. A token is accepted only if signed with that entry's key.
- **Reader promoted to staff** after linking: the link stops working while they are staff.
- **Account suspended, deactivated, awaiting approval or deleted**: a reader token does not bypass that state. The reader sees the list as a visitor would and a plain explanation.
- **Forum closed to registration, invite-only, or with blocked email domains**: no account is created against those rules. The reader sees why they cannot comment, and existing members can still connect.
- **Comment held for approval**: the reader is told it awaits review; it does not appear as published.
- **Token expires while writing**: the submission is refused, the draft text is kept and the reader is asked to sign in again.
- **Topic moved by staff**: the team keeps its rights over the article only if its members can read the new category.
- **Host deleted**: its links, sessions, keys and team rights end. Accounts, topics and comments remain.
- **Feature switched off**: tokens, comment boxes, host pages, team rights and feed checks stop, and embeds behave as they do today. Settings are kept.
- **Feed too large, malformed, slow, or with more than 100 new entries**: the check ends within its limits and reports the outcome. Remaining new entries are picked up in later checks.
- **Team group deleted**: the host is treated as having no team, with the same effects as removing it.

## Requirements *(mandatory)*

### Functional Requirements

#### Reader sign-in

- **FR-001**: A host page MUST be able to sign a reader in by passing the embed a reader token signed with that host's sign-in key, without third-party cookies or a browser permission prompt.
- **FR-002**: The system MUST accept a token only if all of these hold: the signature uses the one expected method and matches the host's current key or its previous key during the grace period; the host claim matches; the required claims are present; it is neither expired nor issued in the future (allowing up to 60 seconds of clock difference); and its lifetime is no longer than the configured maximum.
- **FR-003**: A token MUST be honoured only for articles belonging to the host whose key signed it, for reading, commenting, editing and continuing alike. The system MUST determine the article's host from its own records, not from what the request claims.
- **FR-004**: On first use, the system MUST link the host's reader id to one forum account and reuse that link afterwards. Repeated or simultaneous first uses MUST NOT create duplicates.
- **FR-005**: If no account has the token's email, the system MUST create one with the token's name and email and a username suggested from the name, subject to the forum's registration, approval and blocking rules.
- **FR-006**: An email vouched for only by a host MUST be sufficient to comment but MUST NOT count as proof of ownership elsewhere: it MUST NOT grant staff status or email-based group membership. It becomes confirmed when the reader proves control of the address to the forum.
- **FR-007**: If the token's email belongs to an existing account, the system MUST NOT link it, act as it, or disclose its username or profile until the account holder approves on the forum itself. Approval MUST require being signed in to that account or using a one-time link sent to its email, followed by an explicit confirmation.
- **FR-008**: The approval page MUST name the host and state what is being allowed: commenting, and reading that host's articles, as this account. Approval links MUST work once, expire within one hour and be limited in how often they can be sent to one address.
- **FR-009**: Admin and moderator accounts MUST NOT be linked or used through a reader token. Existing links MUST be inactive while an account has either role.
- **FR-010**: Members MUST be able to see and remove their host connections in their forum preferences. When an account's email is first confirmed to the forum, the holder MUST be shown any connections made before that.
- **FR-011**: A token MUST NOT change an existing account's email, name, username, groups, trust level or roles.
- **FR-012**: The token's avatar MUST be applied when the system creates the account and when it later changes, but only until the member chooses their own avatar. It MUST NOT replace the avatar of an account that existed before linking.
- **FR-013**: An embed session MUST be usable only within the embed, only with the reader token that established it, and never past that token's expiry. It MUST NOT be a forum session, nor be obtainable by knowing a host and reader id.
- **FR-014**: Reader tokens MUST NOT appear in page addresses or logs. The embed MUST accept a token only from a page on the host it belongs to, and the host page MUST pass it only to the forum's own frame.
- **FR-015**: Failed sign-ins, account creation and approval requests MUST be rate limited, with a per-host limit on new accounts so that a leaked key cannot flood the forum. Admins MUST be able to see when that limit is reached.
- **FR-016**: Readers without a valid token MUST see the embed as visitors do today. When commenting is on and either a sign-in address or a page callback is configured, they MUST also see **Sign in to comment**.

#### Comments

- **FR-017**: When commenting is on, the reader is signed in, meets the configured minimum trust level and can read the article's topic, the embed MUST show a comment box naming the account in use.
- **FR-018**: The system MUST check every submission afresh, whatever the embed displayed: commenting is on, the token is valid, the topic is an article of the token's host, the account can read it, and the topic is an ordinary public or category topic open to replies.
- **FR-019**: The only forum rule waived for embedded comments is membership of the groups allowed to reply in the article's category. All other rules MUST apply as on the forum, including suspension and silencing, closed or archived topics, post length, rate limits for the trust level, watched words, spam checks and approval queues.
- **FR-020**: Comments MUST support the forum's Markdown and be sanitised as forum posts are. Uploads MUST NOT be available in the embed.
- **FR-021**: After a successful comment, the embed MUST immediately show the refreshed list including that comment. If it is held for approval or refused, the embed MUST say so and keep the reader's text on refusal.
- **FR-022**: Readers MUST be able to edit and delete, in the embed, comments they made through that host's embed, for as long as the forum allows. The embed MUST NOT be able to change any other post.

#### Members-only articles and shared copies

- **FR-023**: For an article in a read-restricted category, the system MUST return comments only to a signed-in reader whose account can read it at that moment. Everyone else MUST receive only the count and the teaser.
- **FR-024**: The teaser MUST be given only for topics recorded as articles of a configured host. Any other topic a person cannot read, including private messages, MUST be reported as unavailable, as today.
- **FR-025**: Category access MUST be re-evaluated on every load and every submission, and never remembered from sign-in.
- **FR-026**: Any copy of a page kept for reuse MUST contain only what an anonymous visitor may see. A response prepared for a signed-in reader, or containing restricted comments, MUST NOT be stored for or served to anyone else, by the forum or by anything between it and the reader.
- **FR-027**: The embed MUST show a signed-in reader only what an ordinary reader would see. Deleted or hidden comments and moderation details MUST NOT appear there, even for host team members.
- **FR-028**: For articles in public categories, the comment list MUST be shared between visitors and signed-in readers, with personal elements added separately, so that traffic from signed-in readers does not cause a full render per view.

#### Continue on the forum

- **FR-029**: **Open full discussion** MUST open the topic on the forum in a new tab. If that browser is signed in to the linked account, no further step is needed.
- **FR-030**: If the browser has no forum session, the forum MUST offer sign-in to the linked account by a one-time email link or its usual sign-in, including any second factor, and then return the reader to the topic.
- **FR-031**: A reader token, embed session or sign-in key MUST NOT be enough to obtain a forum session. Any reference passed from the embed to the forum MUST be single-use, short-lived and identify only where to go and which account to suggest.
- **FR-032**: Continuing MUST NOT silently replace an existing forum session for another account.

#### Host teams

- **FR-033**: Admins, and only admins, MUST be able to create and delete embeddable hosts and name at most one team group per host. One group may run several hosts.
- **FR-034**: Automatic groups and groups that anyone can join on their own MUST be refused as a team. If a team group later becomes self-joinable, admins MUST be warned in Admin > Embedding.
- **FR-035**: Team members MUST see their hosts under **Embedding** in the user menu and have a host page for each. Every page and action MUST verify current membership of that host's team, or admin status.
- **FR-036**: Team members and admins MUST be able to generate, rotate and immediately revoke the sign-in key. A key MUST be random and unguessable, stored encrypted, shown only once, and absent from logs, settings history and later responses.
- **FR-037**: Ordinary rotation MUST keep the previous key valid for exactly one hour and let sessions already established run to their expiry. Rotating again within that hour MUST retire the oldest key. Immediate revocation MUST end all keys and sessions for the host.
- **FR-038**: Removing or replacing a host's team MUST immediately end the former team's rights and revoke the host's keys. The admin MUST be told beforehand that readers cannot sign in until a new key is installed.
- **FR-039**: Team members MUST be able to turn commenting on or off, and set a sign-in address and feed address. Only web addresses (`http` or `https`) without embedded credentials MUST be accepted.
- **FR-040**: Team members MUST be able to choose the category for new articles, only from categories in which the team's group may create topics. Admins may choose any category. The change MUST NOT move existing topics.
- **FR-041**: Team members MUST NOT be able to change the hostname, allowed paths, publishing user, tags, team or intranet status.

#### Moderation

- **FR-042**: Host team members MUST be able to hide and delete comments, close, pin within the category and unlist topics, and handle flags and held comments in the review queue, for articles of their host in categories they can read.
- **FR-043**: These rights MUST be limited to the host's own article topics, whichever category they are in. They MUST NOT extend to other topics in the category or change with the category setting, and MUST NOT alter the category's own moderation groups.
- **FR-044**: Host team rights MUST NOT include editing others' posts, moving topics to another category, sanctioning accounts, or viewing private messages, email addresses or IP addresses.
- **FR-045**: Moderation by host teams MUST be recorded in the staff action log and review history as category moderators' actions are. Notices to readers MUST refer to "the moderators".

#### Article feed

- **FR-046**: When a feed address is set, the system MUST check it at the configured interval and import new and changed entries from RSS 2.0, Atom 1.0 or a sitemap with modification dates. Topics already created on first visit MUST NOT be duplicated.
- **FR-047**: An entry MUST be imported only if both its link and the final article address belong to the host whose feed is being read, including that host's allowed paths. Belonging to another host on the forum is not enough.
- **FR-048**: A check MUST stop at 5 MB of content, measured after decompression, and at 100 new entries. It MUST have a time limit, MUST NOT load anything referenced by the feed's own markup, and MUST NOT delay other hosts' checks.
- **FR-049**: The host page MUST show the last check's time, status, number of entries and first 2,000 characters of the response, as inert text, to that host's team and admins only.
- **FR-050**: Feed, article, image and avatar retrieval MUST be refused for private or internal network addresses, checked at every redirect and at the time of connection, except as allowed by FR-051.
- **FR-051**: Only admins MUST be able to mark a host as intranet, and only where the operator of the installation permits it. Managed hosting MUST NOT permit it by default. The mark MUST allow private addresses solely for that host's own name and port when retrieving its feed, articles, article images and reader avatars. It MUST NOT allow the forum server itself, link-local or metadata addresses, or any other host, and MUST NOT apply to addresses in readers' comments.

#### Reporting, logging and rollout

- **FR-052**: The host page MUST show, for the last 30 days, comments per article and active commenters, along with totals for commenters, readers signed in, and the share of readers who continued on the forum.
- **FR-053**: Team members and admins MUST be able to download a commenter list for a chosen period with exactly these columns: host reader id, username, name, avatar address, `comments_count`, `last_commented_at`. It MUST cover only articles the person downloading can read, and be available only to them.
- **FR-054**: No page, download, notification, log or error available to host teams may contain a member's email or IP address. Reader ids that are email addresses MUST be refused at sign-in with a clear reason for the host's developers.
- **FR-055**: Downloaded values MUST NOT be interpretable as spreadsheet formulas.
- **FR-056**: The staff action log MUST record team changes, key generation, rotation and revocation, host setting changes with the names of changed fields, intranet changes and commenter list downloads, with the person responsible.
- **FR-057**: The feature MUST be off by default and controlled by one admin setting. While it is off, embeds MUST behave exactly as today.
- **FR-058**: When the feature is enabled, existing hosts MUST keep working with commenting off and no team until configured. Admins of sites with embeddable hosts MUST see a notice pointing to the team setting at general availability.
- **FR-059**: Admins MUST be able to configure the maximum token lifetime (24 hours by default, 168 at most), feed interval (15 minutes by default, 5 at least) and minimum trust level for commenting (0 by default).
- **FR-060**: All reader and team text MUST be translatable, and the comment box, prompts and host page MUST be usable by keyboard and screen reader.

### Key Entities *(include if feature involves data)*

- **Embeddable host**: a site or section whose pages may show embeds. Gains a team, sign-in keys (current, previous and when the previous one lapses), commenting status, sign-in address, feed address, intranet status and last feed result. Keeps its category for new articles.
- **Host team**: an ordinary, non-automatic group named by an admin. Runs one or more hosts; its owners manage membership.
- **Article topic**: a forum topic recorded as the discussion of one article address. The article's address determines its host, and so which tokens and which team apply to it.
- **Reader token**: a short-lived signed statement from a host about one reader: host, reader id, email, optional name and avatar, issue and expiry times.
- **Reader link**: connects one host's reader id to one forum account. Records whether the account was created by the host or approved by its existing holder, and when. Unique per host and reader id.
- **Connection approval**: a pending, single-use, expiring request to link an existing account to a host reader.
- **Embed session**: a temporary record that a particular token's reader is signed in to one host's embeds. Not a forum session.
- **Feed check result**: time, status, entry count and response excerpt of a host's most recent check.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, at least 8% of readers who start to join a conversation post a comment, up from 3.1%.
- **SC-002**: A reader without an earlier forum account, or already connected, can go from finished article to published comment in under 30 seconds with no new tab, sign-up form or cookie prompt, in current Safari, Firefox and Chrome.
- **SC-003**: 95% of embedded comment pages are ready for the reader in under 300 ms of forum processing time.
- **SC-004**: At 40,000 views per minute of one public article, with any mix of visitors and signed-in readers, the full comment list is prepared no more than about once per minute per display variant.
- **SC-005**: In tests covering every order of member, non-member and visitor access, no restricted comment, author or title reaches a person who cannot read the category.
- **SC-006**: In tests using a valid host key and any chosen email, no existing account is linked, used or revealed by username without its holder's approval, and no forum session is obtained.
- **SC-007**: No existing member who approves the connection ends up with a second account.
- **SC-008**: A host team member can complete setup (key, commenting, feed, category) in under 10 minutes without an admin, once the admin has named the team and any intranet status.
- **SC-009**: With the default interval, 95% of new feed articles are open for comments within 15 minutes of appearing in the feed.
- **SC-010**: Support tickets about embedding fall by 50% within two quarters of general availability.
- **SC-011**: A review of every host team page, download and log finds no member email or IP address.
- **SC-012**: Host team members cannot moderate a single topic outside their own articles in permission tests covering shared, changed and restricted categories.

## Assumptions

### Departures from the PRD

These were decided without product review, because nobody was available. Each needs confirmation from the PM and engineering lead. The first three change what readers or design partners were told to expect.

| # | PRD | This specification | Reason |
|---|-----|--------------------|--------|
| 1 | FR-2: link to an existing account on matching email | The account holder approves once per host (FR-007); staff accounts are excluded (FR-009) | Anyone holding a host's key, including an outside agency, could write any email into a token and become that member or an admin. **Effect**: Flow A step 4 has one extra step the first time, and again for each separate host. |
| 2 | FR-4, §7.3: a reader token yields a forum session | The browser needs an existing session or a one-time proof (FR-029 to FR-032) | A key would otherwise open readers' private messages, settings and email address, breaking G5. The described exchange also relies on a cookie set from within the embed, which the PRD notes is blocked. **Effect**: Flow A step 5 has one extra step per browser. |
| 3 | FR-19: same columns as the admin user export | Public profile, counts and the host's own reader id (FR-053) | The admin export has email addresses and IP address, which G5 and Meridian's DPO rule out. The host's reader id still lets desks match their CRM. |
| 4 | FR-13, FR-17, §10: the team ticks **Intranet host** | Admins only, where the operator permits, for that hostname only (FR-051) | Together with the response excerpt, this would let a non-staff team read internal services from the forum's network. **Effect**: Northwind's admin does this once. |
| 5 | §7.4: the team becomes a moderation group of the host's category | Rights cover the host's articles only (FR-043) | The team picks the category, so it could make itself moderator of any category it can post in. Desks sharing a category would moderate each other, and removing a team could remove a group an admin had set. |
| 6 | §7.2: signed-in responses use the existing one-minute shared copy | Shared copies hold only what visitors may see (FR-026, FR-028) | Shared copies are not distinguished by reader, so a member's view could be served to the public. |
| 7 | §7.3: the topic is taken from the request and permission checks are skipped | Topic must be the token host's own article; only the category reply rule is waived (FR-003, FR-018, FR-019) | Otherwise a reader could post to, and read back, any topic, including private messages, staff areas and closed topics. |
| 8 | §7.5: import an entry that belongs to any embeddable host | The entry must belong to the feed's own host (FR-047) | One team could otherwise create or overwrite another team's articles. |

### Answers to the PRD's open questions

- **Key rotation and sessions**: ordinary rotation lets established sessions run to expiry. A separate immediate revocation ends everything, for leaked keys.
- **Moderation notices**: they say "the moderators", matching the forum today and avoiding exposure of desk staff.
- **Backfill of older articles**: not in v1. Older articles still get topics on first visit.
- **WordPress**: packaging is decided outside this repository. This feature supplies the token format and documentation.

### Other assumptions

- Hosts are trusted to say who their own readers are, and nothing more. Once a member approves a host, a holder of that host's key could comment there as that member. The approval page says so, and members can withdraw.
- A key holder can learn that some account uses an email, because the reader is asked to connect it. Avoiding that would require every new reader to confirm by email, which defeats G1. Rate limits reduce the exposure.
- The per-host new-account limit defaults to 5,000 per hour and is adjustable by admins, to allow for large launches. Load testing should confirm the figure.
- Accounts are created on first signed-in view, as in PRD FR-2, not on first comment.
- A departed team member may have kept a copy of the key. Teams should rotate it when someone leaves, and the host page should say so.
- Host pages must not be stored in shared caches with a reader's token in them. The integration guide must state this prominently.
- Naming the author and publishing user of imported articles works as it does today.
- Names visible to customers follow the PRD: the four settings in §11, the host page address `/embed-hosts/:id`, the embed options in §9.2, the token format and claims in §9.1, and the log entries in §12. A setting for the new-account limit and log entries for revocation and intranet changes are additions.

### Dependencies

- Existing embedded comments, article import, groups, review queue, staff action log and forum sign-in.
- Working outbound email, for connection approvals and one-time sign-in.
- Hosts issue tokens from their servers and only for readers whose email they have verified.
- Meridian's subscriber group continues to be kept current by its own system.

### Out of scope for v1

Reactions, likes and polls in the embed; uploads; threaded replies; per-host themes beyond the existing class name option; chat embeds; feed backfill; changes to the WordPress plugin itself; approving several hosts in one step.
