# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments' (v1.2, approved for build; beta 15 Feb 2027, GA 29 Mar 2027; ships in core behind `embed_conversations_enabled`, off by default, area 'Embedding')."

## Context

Discourse can already show a topic's replies under an external article ("embedded comments"), but the embed is read-only. To take part, a reader has to leave the article, sign up or sign in on the forum and find the topic again, and only 3.1% do. Third-party cookie blocking makes the existing in-embed sign-in unreliable: 71% of readers dismiss the browser's storage-access prompt.

This feature makes the embed a place where readers take part:

1. Readers who are signed in on the host site are recognised in the embed and can comment there.
2. Each embeddable host gets a **host team** that runs the host's day-to-day setup and moderation.
3. Articles in members-only categories keep their comments members-only.

Throughout this spec, "the forum" means the Discourse site. A "host" is an embeddable host as configured today.

### Decisions where this spec differs from the PRD

As the PRD is written, some of its design choices conflict with its own goals or let someone gain more access than intended. This spec takes the safe reading in each case. The reasons are recorded here so planning doesn't bring the original designs back.

| # | PRD text | Problem | Decision in this spec |
|---|---|---|---|
| D1 | FR-2: link a reader to an existing forum account whenever the token's email matches | Host teams are mostly non-staff and control the sign-in key, so they can mint a token for any email. Combined with FR-4 (a full forum session), any host team member could sign in as any forum member, including admins. | A reader token may **create** a new account or **resume** an existing link. It may **not** silently take over a pre-existing forum account. To join an existing account, its owner proves ownership once (FR-005). Staff accounts (admins and moderators) can never be linked through a reader token. |
| D2 | §7.3: post with category permission checks skipped entirely | Skipping all permission checks would also skip closed, archived and deleted topics, silenced or suspended users, and read restrictions. It would also let a reader post into any topic id, not only the host's articles. | Only the "may create posts in this category" check is waived (FR-7). Every other posting rule still applies, and the topic must be an article of the token's host (FR-013–FR-015). |
| D3 | §7.2: comment page served from the shared one-minute anonymous cache, including when a reader is identified | Personalised or members-only comment lists would be cached and served to everyone. | Responses for identified readers are never stored in or served from the shared cache. Only the visitor view is shared-cached (FR-020, FR-021). |
| D4 | FR-13 / FR-17: host team members can set the feed URL and tick **Intranet host**, which turns off private-network protection; FR-16 shows the first 2,000 characters of the response | This lets non-staff users make the forum fetch internal addresses (including cloud metadata services) and read the responses. | **Intranet host** can only be turned on by an admin. Feed URLs must be on the host's own domain. Fetches for intranet hosts may reach only the private addresses the admin allowed for that host (FR-033–FR-036). |
| D5 | FR-19: commenter CSV with "the same columns as the admin user list export" | That export includes email, IP address and secondary emails, which breaks G5 and the DPO's beta condition. | The commenter list has public profile fields only (FR-040). |
| D6 | §7.4: the host team becomes category moderator of whatever category the host uses; the team may switch to any category it can create topics in | The team would moderate **every** topic in that category, not just its articles. It could also take over moderation of an unrelated category just by selecting it. | Host teams choose only from categories an admin has approved for the host. Moderation rights apply to the host's current category and are synced as the PRD describes. Admins are warned when an approved category also holds non-host topics (FR-026, FR-027, FR-030). |
| D7 | §7.3: `/embed/session/continue` logs the user in from inside the iframe | A cookie set in a third-party iframe is blocked by the same browsers this feature is designed for, and the call would hand out a full session for whatever the token says. | Continuing uses a single-use, short-lived handoff that the new first-party tab redeems. It is subject to D1 (FR-008). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Signed-in host reader comments under an article (Priority: P1)

Ana is signed in on the publisher's site. The article page passes a short-lived reader token to the embedded comments. The embed shows the comments and a comment box reading "Commenting as **ana_k**". She writes a comment. It appears right away, posted under her forum account with her avatar and badges, and she never leaves the article.

**Why this priority**: This is the core value of the feature (G1, G2). Without it, nothing else matters.

**Independent Test**: Configure a host with a sign-in key and commenting on. Load an article page that passes a valid reader token, post a comment, and confirm it appears in the embed and as a reply on the forum topic, authored by the linked account.

**Acceptance Scenarios**:

1. **Given** a host with commenting on and a valid reader token for a reader who is new to the forum, **When** the embed loads, **Then** the forum creates an account from the token's name and email, links it to the host's reader id, and shows a comment box naming that account.
2. **Given** a reader already linked to an account, **When** they load any article of that host with a fresh token, **Then** they are recognised as the same account and no new account is created.
3. **Given** a signed-in reader, **When** they submit a comment, **Then** it appears in their embed right away, and other readers see it within the normal refresh interval.
4. **Given** a reader token that is expired, has a bad signature, names a different host than the page it is used on, or has `exp` more than the configured maximum after `iat`, **When** the embed loads, **Then** the reader is treated as a visitor and no account is created or changed.
5. **Given** a host with commenting off, **When** a signed-in reader loads an article, **Then** they can read comments but see no comment box, and comment submissions are rejected.
6. **Given** a visitor (no token), **When** they load an article, **Then** they see comments as today and a **Sign in to comment** button that opens the host's sign-in URL, or runs the host page's sign-in callback if it provides one.
7. **Given** a reader whose forum account is silenced or suspended, or whose trust level is below the minimum comment trust level, **When** they load the embed, **Then** no comment box is shown and submissions are rejected with an explanation.
8. **Given** a comment that breaks length, rate-limit, watched-word or spam rules, **When** it is submitted, **Then** it is rejected or queued exactly as it would be on the forum, and the reader sees the reason.

---

### User Story 2 - Existing forum member keeps one identity (Priority: P1)

Fieldnote learner Priya already has a forum account under the same email she uses on Fieldnote. The first time she comments from the embed, she is told an account with her email already exists. She confirms it is hers once, and her embedded comments then appear under that account. After that she clicks **Open full discussion** and arrives on the forum topic already signed in.

**Why this priority**: G2 and the explicit demand from Fieldnote ("must not end up with a second account"). This has to be done safely (decision D1), so it is part of the MVP.

**Independent Test**: Create a forum account. Load the embed with a token carrying that account's email, complete the one-time confirmation, post a comment, and check it is authored by the existing account and no duplicate exists.

**Acceptance Scenarios**:

1. **Given** a token whose email matches an existing non-staff forum account with no link for this host, **When** the reader opens the comment box, **Then** they are offered "Connect your existing forum account". No comment is posted under that account until ownership is confirmed.
2. **Given** the reader confirms ownership (by signing in to the forum account in a first-party window, or with a one-time code sent to the account's email), **When** they return to the embed, **Then** the link is saved and later tokens for that host reader resolve to that account.
3. **Given** a token whose email matches an admin or moderator account, **When** it is used, **Then** no link is made and no session is issued. The reader is told to comment from the forum, and the attempt is logged.
4. **Given** a linked reader, **When** they click **Open full discussion**, **Then** a new tab opens on the topic with the reader signed in as the linked account, and the handoff link can't be used a second time or after it expires.
5. **Given** a linked reader whose token's `avatar_url` changed since last time, **When** they load the embed, **Then** the avatar of an account created by this feature is updated. A pre-existing account's own avatar is left alone.

---

### User Story 3 - Members-only articles keep members-only comments (Priority: P1)

Meridian publishes a subscriber investigation into a category only subscribers can read. Subscribers signed in on Meridian see the 40 comments and the comment box. Visitors and non-subscribers see "40 comments — Members can join this conversation".

**Why this priority**: G4. Without it, publishers can't use the feature for paid content, and comments could leak.

**Independent Test**: Put an article topic in a read-restricted category. Load the embed as a visitor, as a linked reader outside the group, and as a linked reader in the group, and compare what each sees.

**Acceptance Scenarios**:

1. **Given** a read-restricted article, **When** a visitor or a reader who can't read the category loads it, **Then** they see only the comment count and the members teaser: no comment text, authors or comment box.
2. **Given** the same article, **When** a reader whose account can read the category loads it, **Then** they see the comments and, if commenting is on, the comment box.
3. **Given** a reader is added to or removed from the category's groups, **When** they next load an article, **Then** what they see reflects the change.
4. **Given** a members-only article was recently viewed by a member, **When** a visitor loads it right after, **Then** the visitor gets the teaser and never a cached member view.
5. **Given** a reader who can't read the category, **When** they submit a comment to that article directly, **Then** it is rejected.

---

### User Story 4 - Host team sets up and runs its host (Priority: P2)

Tom owns the `culture-desk` group, which an admin named as the team for `culture.meridianpress.example`. Under **Embedding** in his user menu he opens the host page. There he generates a sign-in key, turns on commenting, sets the sign-in URL and the article feed, and later moves new articles to the *Arts & Culture* category, all without involving a forum admin.

**Why this priority**: G3. It removes the admin bottleneck. Commenting works without it because admins can manage hosts too.

**Independent Test**: As an admin, name a group as a host's team. As a non-staff member of that group, open the host page, change each setting, and check each change takes effect and is logged. As a non-member, confirm the page and its actions are refused.

**Acceptance Scenarios**:

1. **Given** an admin names a group as the team of a host, **When** a team member opens their user menu, **Then** **Embedding** lists that host and links to its host page.
2. **Given** a team member on the host page, **When** they generate or rotate the sign-in key, **Then** the new key is shown exactly once. On rotation the previous key keeps working for 1 hour and then stops. The action is logged.
3. **Given** a team member, **When** they change commenting, sign-in URL, feed URL or category, **Then** the change is saved and logged with the changed fields (key values are never logged).
4. **Given** a team member choosing a category, **When** the list opens, **Then** it shows only categories an admin approved for this host.
5. **Given** a sign-in URL that is not an `http`/`https` URL, or a feed URL not on the host's domain, **When** it is saved, **Then** it is rejected with a clear message.
6. **Given** a user who is not on the host's team and not an admin, **When** they request the host page or any of its actions, **Then** access is refused and nothing about the host is revealed.
7. **Given** a member is removed from the team group, **When** they next try a host page action, **Then** it is refused.
8. **Given** a team member, **When** they look at the **Intranet host** option, **Then** it is shown read-only and only admins can change it.

---

### User Story 5 - Host team moderates comments under its articles (Priority: P2)

A reader flags a comment under a Culture article. The flag appears in the review queue of the Culture desk members, who hide the comment and close the topic for the night. Forum moderators don't need to act.

**Why this priority**: G3 and the third most common support request. It relies on the host team existing (Story 4).

**Independent Test**: Make a host team with an approved category. Flag a comment in an article of that host, and check a non-staff team member sees it in the review queue and can hide, delete, close, pin and unlist, with the actions recorded in the staff action log.

**Acceptance Scenarios**:

1. **Given** a host with a team and a category, **When** a comment in that category is flagged, **Then** team members see the flag in their review queue and can act on it.
2. **Given** a team member, **When** they view a topic in the host's category, **Then** they have the same moderation tools category moderators have today, and their actions appear in the staff action log and review history.
3. **Given** the host's category changes, **When** the change is saved, **Then** the team's moderation rights move to the new category. They are removed from the old one unless another host with the same team still uses it.
4. **Given** a host is deleted or its team is removed, **When** that happens, **Then** the team's moderation rights for the category are removed unless another host with the same team still uses that category. Moderation groups an admin set up by hand are never removed.

---

### User Story 6 - New articles get comment topics automatically from a feed (Priority: P2)

The host team sets the section's RSS, Atom or sitemap feed. New articles get topics within the poll interval, so comments are open before anyone visits. The host page shows the last check's time, status, entry count and a short excerpt of the response, so the team can fix feed problems on its own.

**Why this priority**: Northwind and the "new articles don't appear" tickets need it. Comments work without it through today's on-first-visit import.

**Independent Test**: Set a feed URL on a host. Run a poll, and check that topics are created for new entries on the host's domain, entries from other domains are skipped, changed entries update the first post, and the status panel shows the result.

**Acceptance Scenarios**:

1. **Given** a host with a feed URL, **When** a poll is due, **Then** the feed is fetched and a topic is created for each new entry whose link matches the host, up to 100 new entries per check.
2. **Given** an entry whose content or `lastmod` changed, **When** it is polled, **Then** the article topic's first post is updated as the existing import does.
3. **Given** a feed that fails (network error, non-2xx status, over 5 MB, not valid RSS, Atom or sitemap), **When** it is polled, **Then** nothing is imported, and the host page shows the time, the status or error and the response excerpt (up to 2,000 characters).
4. **Given** a host not marked intranet, **When** the feed or an article URL resolves to a private, loopback or link-local address, **Then** the fetch is refused like any other outbound fetch, and the status shows that.
5. **Given** an admin marks a host as **Intranet host** and lists its allowed private address ranges, **When** the feed and articles are on those ranges, **Then** they are fetched and imported. Addresses outside those ranges, including link-local and cloud metadata addresses, are still refused.

---

### User Story 7 - Host team sees activity and downloads the commenter list (Priority: P3)

The host page shows comments per article and active commenters over the last 30 days. Team members can download a CSV of the readers who commented in a chosen period, to match commenters to their CRM by the host's own reader id. The CSV never contains readers' contact details.

**Why this priority**: Useful for publishers, but not needed for readers to comment or for teams to moderate.

**Independent Test**: With comments from several readers, view the report and download the CSV. Check the counts and that the columns contain no email, IP address or other private data.

**Acceptance Scenarios**:

1. **Given** comments in the last 30 days, **When** a team member opens the host page, **Then** they see comments per article and the number of active commenters.
2. **Given** a team member picks a period and downloads the commenter list, **Then** they get one row per reader who commented on the host's articles in that period, with public profile fields, the host's reader id, `comments_count` and `last_commented_at`, and the download is logged.
3. **Given** any commenter list, **When** it is checked, **Then** it contains no email address, IP address, secondary emails or other non-public account data.

---

### User Story 8 - Admin names host teams and controls the boundaries (Priority: P1)

In Admin > Embedding an admin creates hosts as today and, for each host, names an optional team group, approves the categories the team may use, and decides whether the host is an intranet host. Existing hosts keep working unchanged until the admin acts.

**Why this priority**: Every host team capability depends on it, and it is where the security boundaries (D4, D6) are set.

**Independent Test**: Edit an existing host and set a team, approved categories and intranet ranges. Confirm the changes are logged, and confirm a host with no team behaves exactly as before.

**Acceptance Scenarios**:

1. **Given** an existing host, **When** the feature setting is turned on, **Then** the host still embeds comments read-only, with commenting off, until a team or admin turns commenting on.
2. **Given** an admin sets or changes a host's team, **Then** the change is logged as `embed_host_team_changed` and moderation is synced (Story 5).
3. **Given** an admin approves a category for a host that already holds topics not imported from that host, **When** they save, **Then** they are warned that the team will moderate all topics in that category.
4. **Given** the master setting `embed_conversations_enabled` is off, **Then** none of the new reader, comment, host page or feed behaviour is available, and embeds behave exactly as today.

---

### Edge Cases

- **Key rotation**: Tokens signed with the previous key are accepted for 1 hour after rotation, then refused. Embed sessions already in progress run to their token's expiry (PRD open question 1). Host teams and admins can also **End all reader sessions** for a host if a key is compromised.
- **Replayed or long-lived token**: A token whose `exp − iat` is more than `embed_reader_token_max_age_hours`, whose `iat` is in the future (beyond a small clock-skew allowance), or that is missing `host`, `sub`, `email`, `iat` or `exp` is refused.
- **`host` claim mismatch**: A token's `host` must name a configured host, be verified only with that host's key, and match the host of the article it is used on. Otherwise the reader is treated as a visitor.
- **Same `sub`, different email later**: The saved link wins. A changed email in later tokens does not move the reader to another account, and the account's email is not changed.
- **Two hosts, same email**: Each host's reader link is separate. The second host resolves to the same forum account only after the same ownership confirmation (D1), unless the account was created through a reader token from a host with the same team.
- **Topic of another host**: A comment submitted for a topic that isn't an article of the token's host is refused.
- **Closed, archived, deleted or unlisted topic**: The comment box is hidden and submissions are refused, just as replies are refused on the forum.
- **Editing and deleting**: Readers can edit and delete their own embedded comments within the forum's normal edit and delete windows and rules. They can't touch anyone else's.
- **Account deleted, anonymised or staged**: The link is removed. The next token creates a new account only if the email is free.
- **Username collision**: A suggested username that is taken gets the forum's usual suffix.
- **Host deleted**: Its reader links and sessions are removed. Topics and posts stay, as today.
- **Feed with more than 100 new entries**: The 100 newest are imported and the rest are picked up on later checks. Older pages are not backfilled (PRD open question 3).
- **Host team includes a staff member**: Staff permissions are unchanged. Host team membership never adds staff rights.
- **Very busy article**: Visitors keep the one-minute shared cache. Identified readers are served individually, and their own new comment shows up from the submit response.
- **Moderation notices**: Readers see the forum's standard wording ("the moderators"), not the team name (PRD open question 2).

## Requirements *(mandatory)*

### Functional Requirements

**Feature control**

- **FR-001**: Everything in this feature MUST be inactive while `embed_conversations_enabled` is off (default off). The existing embed behaviour MUST be unchanged in that state.
- **FR-002**: Admins MUST be able to configure `embed_reader_token_max_age_hours` (default 24, range 1–168), `embed_feed_poll_minutes` (default 15, minimum 5) and `embed_comment_box_min_trust_level` (default 0).

**Reader sign-in**

- **FR-003**: A host page MUST be able to identify a reader to the embed by passing a reader token signed with the host's sign-in key. The token carries the host, the reader's host id (`sub`), a verified email, an optional name and avatar URL, and issued-at and expiry times. The forum MUST check the signature, the host, the required claims, expiry and maximum age. Any token that fails a check MUST be treated as a visitor.
- **FR-004**: On first use of a valid token for a host reader with no saved link, the forum MUST create a new account (email treated as confirmed, name from the token, username suggested from the name) and link it to that host reader, **provided no account with that email exists**.
- **FR-005**: If an account with the token's email already exists and isn't yet linked for this host reader, the forum MUST NOT act as that account until its owner confirms ownership once, either by signing in to the forum in a first-party window or with a one-time code sent to the account's email. The forum MUST then save the link.
- **FR-006**: Admin and moderator accounts MUST NOT be linked, created or acted as through a reader token. Such attempts MUST be refused and logged.
- **FR-007**: For accounts created by this feature, the avatar MUST be taken from the token's `avatar_url` when the account is created and whenever that URL changes. The image MUST be fetched with the forum's normal outbound-fetch protections, which no host setting can turn off.
- **FR-008**: A linked reader MUST be able to choose **Open full discussion** and arrive on the topic in a new tab, signed in as the linked account. The forum MUST do this through a handoff that can be redeemed once, expires within 2 minutes and is tied to that topic. The handoff MUST NOT be available for staff accounts (FR-006) or for accounts that are suspended or not active.
- **FR-009**: A reader's embed sign-in MUST be accepted only by the embed endpoints. It MUST NOT act as a forum session, and it MUST last no longer than the token's expiry.
- **FR-010**: Readers who aren't identified MUST see the embed as visitors do today, plus a **Sign in to comment** button. The button MUST send them to the host's sign-in URL, or call the host page's own sign-in callback if one is configured.

**Commenting**

- **FR-011**: When commenting is on for the host and the reader is identified, can see the topic, meets the minimum comment trust level and is allowed to post, the embed MUST show a comment box that says which account the reader is commenting as.
- **FR-012**: Comments MUST be Markdown replies to the article topic and follow all the forum's normal posting rules for that account: length, rate limits, trust-level limits, watched words, spam checks, approval queues, and silenced or suspended status.
- **FR-013**: Being able to create posts in the article's category MUST NOT be required. This is the only forum permission waived for host readers.
- **FR-014**: A comment MUST be accepted only for a topic that is an embedded article of the token's host, that the reader can see, and that is open (not closed, archived, deleted or unlisted).
- **FR-015**: Comments MUST be refused when commenting is off for the host, whatever the client sends.
- **FR-016**: After a successful submission, the embed MUST show the refreshed comment list including the new comment, in one round trip.
- **FR-017**: Readers MUST be able to edit and delete their own embedded comments under the forum's normal edit and delete rules and time limits, and no others.
- **FR-018**: Uploads, reactions, likes, polls, nested replies and per-host themes beyond the existing class name are out of scope. Readers reach those features through **Open full discussion**.

**Members-only articles and caching**

- **FR-019**: For an article in a category the viewer can't read, the embed MUST show only the comment count and the teaser "Members can join this conversation", with no comment content, author details or comment box.
- **FR-020**: Comment views for identified readers MUST NOT be stored in, or served from, a cache shared between viewers.
- **FR-021**: The visitor view MUST keep the existing shared cache of about one minute. Sending a reader token MUST NOT be able to alter what visitors get from that cache.
- **FR-022**: Changes to a reader's group membership MUST be reflected the next time they load an article.

**Host teams and the host page**

- **FR-023**: Admins MUST be able to name at most one team group per host. A group MAY be the team of several hosts. Changes MUST be logged as `embed_host_team_changed`.
- **FR-024**: Team members MUST see their hosts under **Embedding** in the user menu. Each host links to a host page that only team members and admins can see.
- **FR-025**: On the host page, team members and admins MUST be able to generate or rotate the sign-in key, turn commenting on or off, set the sign-in URL and feed URL, choose the host's category, view feed status and reporting, download the commenter list, and end all reader sessions.
- **FR-026**: The categories a team can choose from MUST be limited to the categories an admin has approved for that host. Admins MUST be able to manage that approved list.
- **FR-027**: Admins MUST be warned when they approve a category that holds topics not imported from that host, because the team will be able to moderate the whole category.
- **FR-028**: A sign-in key MUST be a newly generated random secret. It MUST be shown only once when created, and stored so it can't be read back from the forum's data or interfaces. On rotation the previous key MUST stay valid for 1 hour only. Key actions MUST be logged as `embed_host_key_rotated` without the key value.
- **FR-029**: Settings changes MUST be logged as `embed_host_settings_changed` with the actor and the names of the changed fields. Commenter list downloads MUST be logged as `embed_commenter_list_downloaded`.
- **FR-030**: The sign-in URL MUST be an absolute `http` or `https` URL. The feed URL MUST be an `http` or `https` URL on the host's own domain.

**Host team moderation**

- **FR-031**: A host's team MUST get the forum's existing category-moderator abilities for the host's current category: review queue, flags, hide, delete, close, pin, unlist and the post admin menu. Their actions MUST appear in the staff action log and review history.
- **FR-032**: When a host's category or team changes, or the host is deleted, the forum MUST update the moderation grant. A grant MUST be removed only if it was created for a host and no other host with the same team still uses that category. Grants an admin set up by hand MUST NOT be removed.

**Article feeds**

- **FR-033**: When a host has a feed URL, the forum MUST check it every `embed_feed_poll_minutes`. It MUST accept RSS 2.0, Atom 1.0 and sitemaps (using `lastmod`) up to 5 MB, and create topics for at most 100 new entries per check whose link matches the host. Changed entries MUST update the article topic as the existing import does.
- **FR-034**: Each check MUST record its time, HTTP status or error, entry count and the first 2,000 characters of the response, and the host page MUST show them.
- **FR-035**: Only admins MUST be able to mark a host as **Intranet host** and set which private address ranges the forum may reach for it. Team members MUST see this setting read-only.
- **FR-036**: For intranet hosts, feed and article fetches MAY reach only the private address ranges the admin allowed for that host. Loopback, link-local and cloud metadata addresses MUST always be refused. All other hosts MUST keep the forum's standard outbound-fetch protections.

**Reporting and privacy**

- **FR-037**: The host page MUST show comments per article and active commenters over the last 30 days.
- **FR-038**: The host page and any data shown to or exported for team members MUST NOT include readers' email addresses, IP addresses or other non-public account data (G5).
- **FR-039**: Team members MUST be able to download a commenter list as CSV for a period they choose.
- **FR-040**: The commenter list MUST have one row per reader who commented on the host's articles in that period. The columns are: user id, username, name, the host's reader id (`sub`), trust level, account created date, `comments_count` and `last_commented_at`. It MUST NOT include email, secondary emails, IP address, suspension or silence details, or staff flags.

**Rollout**

- **FR-041**: Hosts that exist when the feature is enabled MUST keep working unchanged, with commenting off and no team, until an admin acts. Sites with embeddable hosts MUST see an admin notice pointing to the host team setting.
- **FR-042**: All new user-facing text MUST be translatable.

### Key Entities

- **Embeddable host** (existing, extended): a site allowed to embed comments. New attributes: optional team group, sign-in key and previous key with its expiry, commenting on/off, sign-in URL, feed URL, intranet flag with allowed private address ranges (admin-only), approved categories (admin-only), and the last feed check result (time, status, entry count, excerpt). The existing host category is now editable by the team within the approved list.
- **Host team**: an existing forum group named by an admin for one or more hosts. Membership is managed by the group's owners as today.
- **Reader link**: connects a host's reader (`host` + `sub`) to one forum account. Unique per host and `sub`. Records how it was made (new account or confirmed existing account).
- **Embed session**: a short-lived record that an identified reader is active in the embed of one host. It lasts no longer than the token's expiry, is valid only for embed endpoints, and can be ended for a whole host.
- **Continue handoff**: a single-use, short-lived (≤ 2 minutes) grant to open one topic on the forum signed in as a linked non-staff reader.
- **Host moderation grant**: a category moderation group entry created because of a host. It is marked so the sync can tell it apart from grants an admin made by hand.
- **Feed check result**: the latest outcome of polling a host's feed, stored on the host.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, at least 8% of readers who are signed in on the host and view comments go on to post at least one comment (baseline: 3.1% of readers who click through post).
- **SC-002**: A signed-in host reader can post their first comment without leaving the article page, without a second sign-up and without any browser storage or cookie prompt, in 100% of supported browsers (current Safari, Firefox, Chrome, Edge).
- **SC-003**: 95% of comment views load in under 300 ms. An article getting 40,000 views a minute causes no more than one full comment page render per minute for visitors.
- **SC-004**: Support tickets tagged "embedding" fall by 50% within two quarters of GA.
- **SC-005**: A host team can set up a new host end to end (key, commenting, feed, category) in under 10 minutes without contacting a forum admin.
- **SC-006**: New feed entries get comment topics within one poll interval (15 minutes by default) in 99% of checks where the feed is reachable.
- **SC-007**: Zero cases where a reader sees comment content of a members-only article they can't read, or where a team member receives a reader's email or IP address, as verified by security review and automated tests before beta.
- **SC-008**: Zero duplicate forum accounts created for readers whose email already belongs to a forum account (Fieldnote requirement).
- **SC-009**: No reader token, host team action or feed setting can give anyone a forum session as a staff account or as an account whose ownership wasn't confirmed, as verified by security review before beta.

## Assumptions

- **Open question 1 (key rotation vs sessions)**: Sessions run to their token's expiry after rotation, following the PRD's leaning and Meridian's monthly rotation. An explicit "End all reader sessions" action covers compromised keys.
- **Open question 2 (moderation notices)**: Readers see the forum's standard moderator wording, not the team name. This keeps existing notice templates and avoids naming editorial staff.
- **Open question 3 (feed backfill)**: No pagination or backfill of older entries in v1, following the PRD's leaning.
- **Open question 4 (WordPress snippet)**: Outside this repository. The spec only requires the token format to be documented with examples for Node, PHP and Python.
- **Account linking (D1)**: Email-match linking needs one confirmation by the account owner, and staff accounts are never reachable through reader tokens. This trades a small amount of friction for existing members to prevent host teams from taking over accounts. Accounts newly created from a token still treat the email as confirmed, as the PRD specifies.
- **Permission waiver scope (D2)**: Only the category "create post" permission is waived. Hosts decide who their readers are, but the forum's safety rules still apply.
- **Caching (D3)**: Responses for identified readers are personalised and not shared-cached. G6 is met because the high-volume traffic is visitors. Identified readers are a small share, and their requests cost about the same as a normal signed-in topic view.
- **Intranet hosts (D4)**: Turning off private-network protection is a trust decision for the site operator, so it belongs to admins, scoped to address ranges they name. Northwind's case (Flow E) is handled by an admin ticking the box once with `10.20.0.0/16`. The team still manages the feed URL on its own.
- **Commenter list columns (D5)**: The PRD's purpose (matching to the host CRM) is served by the host's own reader id (`sub`), which the host already knows. Contact data isn't needed and would breach G5.
- **Category choice (D6)**: An admin-approved category list keeps G3 (teams move between their own sections without tickets) while stopping a team from gaining moderation of unrelated categories.
- **Continue flow (D7)**: A first-party one-time handoff is used because cookies set inside a third-party iframe are blocked by the browsers this feature targets.
- The host's existing allowed-paths and host matching rules decide which feed entries and article URLs belong to a host.
- Comments are shown in post order with the existing embed post limit. The existing "Continue discussion" link becomes **Open full discussion**.
- Host team members are ordinary forum users. Membership adds no staff rights beyond category moderation of the host's category.
- Group owners manage team membership with existing group tools. No new membership UI is needed.
- Out of scope for v1: reactions, likes, polls, uploads, nested replies, per-host themes, chat embeds, and the per-host analytics dashboard beyond FR-037 (the "% continued on forum" metric is collected for internal measurement only).
- Dependencies: the existing embedding feature (hosts, article import, embed script), category moderation groups, the review queue, the staff action log, the forum's outbound-fetch protections, and the CSV export infrastructure.
