# Feature Specification: Embedded Conversations

**Feature Branch**: `001-embedded-conversations`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD — Embedded Conversations: sign in, comment and moderate right inside embedded Discourse comments" (v1.2, approved for build; beta 15 Feb 2027, GA 29 Mar 2027). References to "PRD" below, such as "PRD FR-7" or "PRD §7.3", point to that document.

**Summary**: Comments embedded under an article are read-only today. This feature lets readers who are signed in on the host site comment under the article, lets each host's own team set up and moderate its host, and keeps comments on members-only articles visible only to members. It ships off by default.

**Read first**: In several places the PRD's proposed mechanism conflicts with its own goals or with how the forum works today. This specification keeps the goals and changes the behavior. Each change is listed under [Deviations from the PRD](#deviations-from-the-prd) for the product and engineering leads to review.

### Terms

| Term | Meaning |
|---|---|
| **Host** | An embeddable host: a site, or a section of a site, allowed to embed the forum's comments |
| **Host's article** | An article whose address matches that host's address rules, and its topic, in whatever category the topic now lives. An article belongs to exactly one host |
| **Visitor** | Anyone reading an article without a valid reader token |
| **Host reader** | A reader signed in on the host site, identified by a reader token |
| **Reader token** | A short-lived signed statement from the host site saying who the reader is |
| **Sign-in key** | The host's secret, used to sign reader tokens |
| **Reader link** | The remembered connection between a host's reader and a forum account |
| **Confirmed link** | A reader link that the account's owner has approved from the forum side (FR-010) |
| **Host team** | The group an admin named to run a host. Most members are not forum staff, and some work for outside agencies |
| **Restricted article** | A host's article whose topic is in a category not everyone can read |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Comment under the article (Priority: P1)

A reader who is signed in on the host site opens an article, sees "Commenting as **name**" under the comments, writes a comment and sees it appear at once. No new tab, second sign-up or cookie prompt is involved. A reader with no forum account gets one automatically. A reader whose email already belongs to a forum account is asked once to confirm that the account is theirs; from then on they comment as that account.

**Why this priority**: This is the core of the feature and the most-requested embedding improvement. Everything else supports it.

**Independent Test**: Give a test host a sign-in key and turn commenting on. Load an article with a token for a new reader and post a comment. Repeat with a token whose email matches an existing member, before and after that member confirms the link.

**Acceptance Scenarios**:

1. **Given** commenting is on and the token's email has no forum account, **When** the reader opens an article, **Then** an account is created and linked, and the comment box shows "Commenting as" with its username.
2. **Given** a signed-in reader, **When** they submit a valid comment, **Then** it appears in the list straight away without a page reload, and also appears on the forum topic under the same account.
3. **Given** the token's email belongs to an existing member and there is no confirmed link, **When** the reader opens an article, **Then** they see the visitor view and a prompt to confirm the account once, no second account is created, and nothing can be posted or read as that member.
4. **Given** that member has confirmed the link, **When** they next open an article on that host, **Then** they comment as their existing account, with its username, avatar, badges and trust level, and are not asked again.
5. **Given** a token whose email belongs to an admin or moderator, **When** it is presented, **Then** the embed does not act as that account and shows the visitor view with a pointer to the forum.
6. **Given** a token that is expired, altered, signed with another host's key or valid for longer than allowed, **When** it is presented, **Then** the reader sees the visitor view and no account, link or comment is created.
7. **Given** a reader who is not signed in on the host site, **When** they open an article, **Then** they see the comments as today, with a **Sign in to comment** button that leads to the host's sign-in page or triggers the page's own sign-in dialog.
8. **Given** a reader signed in through host A, **When** they submit a comment naming a topic that is not one of host A's articles, **Then** it is refused, and the response reveals nothing about that topic.
9. **Given** a reader with a recent comment of their own, **When** they edit or delete it in the embed within the forum's normal time limit, **Then** the change shows in the embed and on the forum.
10. **Given** a comment that the forum's rules hold for approval, **When** it is submitted, **Then** the reader is told it is awaiting approval and it is not shown publicly.

---

### User Story 2 - Members-only articles keep members-only comments (Priority: P1)

A subscriber opens a members-only article and sees its comments and the comment box. Anyone else sees only the comment count and "Members can join this conversation".

**Why this priority**: Showing signed-in readers different content must not leak restricted conversations. This has to ship together with Story 1.

**Independent Test**: Put an article's topic in a restricted category. Load it alternately as a member, a non-member and a visitor within the same minute, in every order, and check each view.

**Acceptance Scenarios**:

1. **Given** a restricted article with 40 comments, **When** a reader whose account can read the category opens it, **Then** they see the comments and, if commenting is on, the comment box.
2. **Given** the same article, **When** a visitor or a reader without access opens it, **Then** they see "40 comments — Members can join this conversation", and no comment text, commenter names, avatars or topic content.
3. **Given** a member has just loaded the article, **When** a visitor loads the same address immediately afterwards, **Then** the visitor sees only the count and teaser.
4. **Given** a reader is removed from the category's groups, **When** they next load the article, **Then** they see only the count and teaser. **Given** they are added, **Then** they see the comments.
5. **Given** a reader who cannot read the category, **When** they try to submit a comment to the article directly, **Then** it is refused, even though host readers do not need the category's reply permission.
6. **Given** an address naming a restricted topic that is not any host's article, **When** it is requested through the embed, **Then** no count, teaser or other sign that the topic exists is returned.

---

### User Story 3 - A host team sets up its own host (Priority: P2)

An admin names a group as a host's team. A team member opens **Embedding** in their user menu, chooses the host, and on the host page generates the sign-in key, turns on commenting, and sets the sign-in address, article feed and category.

**Why this priority**: It takes routine embedding work off forum admins. Until it ships, admins can configure Story 1 on the same page.

**Independent Test**: Name a non-staff group as team of one of two hosts. As a member, complete every setting on that host, then confirm the other host is unreachable.

**Acceptance Scenarios**:

1. **Given** an admin has named a group as a host's team, **When** a member opens their user menu, **Then** **Embedding** lists exactly the hosts whose team they belong to.
2. **Given** a team member on the host page, **When** they generate a key, **Then** it is shown once and cannot be viewed again by anyone.
3. **Given** a key is rotated in the normal way, **When** a token signed with the previous key arrives within 1 hour, **Then** it is accepted; after 1 hour it is refused.
4. **Given** a key may have leaked, **When** a team member or admin chooses to rotate and revoke immediately, **Then** the previous key and all current embed sign-ins for that host stop working at once.
5. **Given** a team member chooses a category, **When** the list is shown, **Then** it contains only categories in which the team's group may create topics, and any other choice is refused.
6. **Given** a person who is neither in the host's team nor an admin, **When** they request the host page or any of its actions, **Then** they are refused without learning the host's settings.
7. **Given** an admin changes or removes a host's team, **When** the change is saved, **Then** the former team loses access immediately and the host's keys and current embed sign-ins are revoked.

---

### User Story 4 - A host team moderates its own comments (Priority: P2)

A reader flags a comment under a host's article. The host's team sees the flag in the review queue, hides the comment and closes the topic. The forum's moderators do not need to act.

**Why this priority**: Publishers will not open commenting widely if every flag goes to two forum admins.

**Independent Test**: Put a host's article and an unrelated topic in the same category. Flag a post in each. Check that the team can see and handle only the first.

**Acceptance Scenarios**:

1. **Given** a flagged comment under a host's article, **When** a team member opens the review queue, **Then** the flag is there and they can handle it.
2. **Given** a host's article, **When** a team member moderates it, **Then** they can hide and delete comments and close, pin (within its category) and unlist the topic.
3. **Given** a topic in the same category that is not one of the host's articles, **When** a team member views it, **Then** they have no moderation tools or review items for it.
4. **Given** the team changes the host's category, **When** new articles arrive, **Then** they go to the new category, and the team can still moderate earlier articles in the old one.
5. **Given** a team member is handling a comment, **When** they view the comment, its author or its review item, **Then** no email address or IP address is shown.
6. **Given** a person leaves the team's group, **When** they next act, **Then** they no longer have any host moderation powers.

---

### User Story 5 - Continue on the forum (Priority: P2)

A host reader clicks **Open full discussion**. The topic opens on the forum in a new tab with them signed in as the same account.

**Why this priority**: It turns commenters into forum members, but commenting is useful without it.

**Independent Test**: In a browser that blocks third-party cookies, follow the button as a reader with a confirmed link, a reader whose email is not yet confirmed, and a suspended reader.

**Acceptance Scenarios**:

1. **Given** a reader with a confirmed link and a browser that blocks third-party cookies, **When** they click **Open full discussion**, **Then** the topic opens and they are signed in as the same account.
2. **Given** a reader whose account was created from the embed and whose email the forum has not confirmed, **When** they click it, **Then** they are asked to confirm by email once and are then signed in and taken to the topic.
3. **Given** an account that is suspended, awaiting approval, or required to use a second factor, **When** its reader clicks the button, **Then** the forum's normal sign-in rules apply.
4. **Given** the address used to continue has already been used, has expired or is opened in another person's browser after use, **When** it is opened, **Then** it signs nobody in.
5. **Given** the browser is already signed in to the forum as a different account, **When** the reader continues, **Then** the account is not switched without their explicit agreement.
6. **Given** a visitor or an unlinked reader, **When** they open the full discussion, **Then** they get the topic as today, without being signed in.

---

### User Story 6 - New articles are open for comments when published (Priority: P3)

The team sets the host's article feed. New articles get topics within one check interval. The host page shows what happened at the last check, so the team can fix problems itself.

**Why this priority**: It removes a common support request. Articles without a feed still get topics on first visit, as today.

**Independent Test**: Point a host at a test feed, add an entry, change an entry, add an entry belonging to a different host, then break the feed. Check topics and the reported status each time.

**Acceptance Scenarios**:

1. **Given** a valid feed, **When** a new article is listed, **Then** its topic exists within one check interval plus normal processing time, without anyone visiting the article.
2. **Given** a listed article changes, **When** the feed is next checked, **Then** the topic's first post is updated and no second topic is created.
3. **Given** an entry whose address, or final address after redirects, is not this host's article, **When** the feed is checked, **Then** the entry is ignored, even if it belongs to another host on the forum.
4. **Given** a feed that fails, **When** a team member opens the host page, **Then** they see the time, response status, entry count and the first 2,000 characters of the response as plain text.
5. **Given** an admin has approved a host for intranet access, **When** the team ticks **Intranet host**, **Then** feeds, articles and images on the approved internal addresses are fetched.
6. **Given** a host without that approval, **When** a team member tries to turn on **Intranet host** or uses a feed that leads to an internal address, **Then** it is refused, and the host page shows none of the internal response.

---

### User Story 7 - Host reporting (Priority: P3)

The team sees how its articles are doing and downloads a list of commenters to match against its subscriber records, without receiving anyone's contact details.

**Why this priority**: Useful for running the host, but not needed for conversation to happen.

**Independent Test**: With comments from linked and unlinked members on two hosts, download the list for one host and check its rows and columns.

**Acceptance Scenarios**:

1. **Given** comments in the last 30 days, **When** a team member opens the host page, **Then** they see comments per article and the number of active commenters.
2. **Given** a chosen period, **When** a team member downloads the commenter list, **Then** it has one row per person who commented on that host's articles in that period, with only the columns in FR-045.
3. **Given** a commenter linked through a different host, **When** the list is downloaded, **Then** the other host's reader id does not appear.
4. **Given** any download, **When** it completes, **Then** the staff action log records who downloaded which host's list and for which period.

---

### Edge Cases

- **Commenting is turned off while a reader is writing**: the submission is refused with a clear message and the reader's text is kept in the box.
- **The token expires while the page is open**: the next action asks the reader to sign in again; unsent text is kept.
- **The topic is closed, archived or deleted, or is in slow mode**: the forum's normal rules apply. For closed and archived topics the comment box is replaced by a short explanation.
- **The topic has more comments than the embed shows**: a reader's new comment is still shown to them after posting.
- **The article has no topic yet**: the embed shows its loading state as today, and the comment box appears once the topic exists.
- **An article's category becomes restricted**: a copy already prepared for visitors may be shown for up to one minute, as today. No copy prepared for a member is ever shown to anyone else.
- **Two hosts share a domain and differ only by section**: the article's address decides the host, and only that host's key is accepted for it.
- **Two first visits arrive together for the same new reader**: one account and one link result.
- **The token's email or name changes for a linked reader**: the link stays with the same account, and the account's email and name are not changed.
- **A member confirms, then regrets it**: they can see and disconnect their linked hosts in their forum preferences.
- **An address claimed by a host later turns out to belong to someone who joins the forum directly**: once that person proves they own the email, the earlier host link stops working until they confirm it.
- **A linked member becomes staff, or is suspended, silenced, deactivated or deleted**: the embed applies the change on their next request, even if their token is still valid.
- **A host is deleted**: its keys, reader links and embed sign-ins are removed. Accounts and comments remain. Adding the same host again does not restore old links.
- **A host team's group is deleted**: treated as removing the team.
- **The host's category is one the team cannot read, or is later deleted**: the host page says so. The team gets no access to topics it cannot read.
- **The feed is too large, malformed, very slow or full of new entries**: the check stops safely, reports the reason and does not delay other hosts. Entries beyond the per-check limit are picked up in later checks.
- **The feature is switched off site-wide**: embeds return to today's read-only behavior. Embed sign-in, host pages, host team moderation and feed checks stop. Configuration, accounts and comments are kept.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability

- **FR-001**: The feature MUST be controlled by one site-wide setting, off by default. While it is off, embeds MUST behave exactly as today and none of the new abilities may be used.
- **FR-002**: Existing hosts MUST keep working unchanged after upgrade. Commenting MUST be off for every host until a team member or admin turns it on.

#### Reader sign-in

- **FR-003**: A host site MUST be able to sign a reader in by supplying a reader token to the embed. A token MUST state the host, the reader's id there, their email, and issue and expiry times, and MAY state a display name and avatar address.
- **FR-004**: The system MUST accept a token only if it is signed with the current key, or the still-valid previous key, of the host that owns the article being shown; names that host; has not expired; was not issued in the future (allowing for small clock differences); and is valid for no longer than the site's maximum (default 24 hours, at most 168). It MUST check this for every action that relies on the token.
- **FR-005**: A token that is not accepted MUST result in the visitor view. It MUST NOT create or change anything, and the message MUST NOT reveal whether an account exists.
- **FR-006**: Embed sign-in MUST work when the browser blocks third-party cookies and MUST NOT trigger a cookie or storage prompt.
- **FR-007**: Reader tokens MUST NOT appear in page addresses, logs or error reports, and the embed MUST exchange them only between the host's page and the forum.
- **FR-008**: Being signed in to the embed MUST NOT be a forum login. It MUST allow only reading that host's articles, commenting on them, managing one's own comments there, and starting **Open full discussion**. On any other topic or host the reader MUST be treated as a visitor.
- **FR-009**: When a token is accepted for a reader with no link, and no account has the token's email, the system MUST create and link an account, using the token's name and suggesting a username from that name, never from the email address. The new account's email MUST NOT count as confirmed until its owner confirms it to the forum. Until then it MUST NOT give group membership, staff status or any other right the forum grants on the strength of a confirmed email.
- **FR-010**: When an account with the token's email already exists, the system MUST NOT create another account and MUST NOT act as the existing one until its owner confirms the link once. The owner confirms while signed in to the forum or through a one-time link sent to the account's email. The confirmation MUST name the host and say what it allows, including that the host will be able to match the account to its own reader and sign it in to the forum.
- **FR-011**: Admin and moderator accounts MUST NOT be linked, commented as, or signed in through a reader token. This MUST also apply to accounts that become staff after being linked.
- **FR-012**: Once linked, a reader MUST be recognized by the host and their id there, not by email. A later change to the token's email MUST NOT move the link to another account or change the account's email.
- **FR-013**: Members MUST be able to see and disconnect the hosts linked to their account. After disconnecting, that host MUST NOT be able to act as the account again without a new confirmation.
- **FR-014**: If the owner of an account created from the embed proves ownership of its email through any other forum route, existing host links to that account MUST stop working until the owner confirms them.
- **FR-015**: The avatar from the token MUST be used when an account is created from the embed, and updated when the token's address changes, unless the member has chosen an avatar on the forum. It MUST NOT replace the avatar of an account that existed before linking. Failure to fetch it MUST NOT block sign-in.
- **FR-016**: Account creation and use MUST follow the forum's own rules: blocked emails and domains, closed or invite-only registration, required approval, suspension, silencing and deactivation. A reader stopped by one of these MUST get the visitor view with a short explanation.
- **FR-017**: The system MUST limit how many accounts and confirmation emails one host can cause to be created or sent in a period, and MUST send at most 3 link confirmation emails to one address in 24 hours across all hosts. Readers over the limit MUST still be able to read as visitors.
- **FR-018**: Visitors on a host with commenting on MUST see **Sign in to comment**. It MUST open the host's sign-in address or, if the page supplies its own handler, run that instead. The button MUST be hidden if neither exists. Sign-in addresses MUST be ordinary web addresses.

#### Continue on the forum

- **FR-019**: **Open full discussion** MUST open the article's topic on the forum with the reader signed in as the same account, including when third-party cookies are blocked, provided the link is confirmed or, for an account created from the embed, the owner has confirmed its email. If not, the reader MUST be offered that one-time confirmation on the way.
- **FR-020**: The hand-off to the forum MUST work once only, expire within 60 seconds of being issued, lead only to the article's topic, and never replace an existing forum login as another account without the person's agreement.
- **FR-021**: The hand-off MUST respect the forum's sign-in rules, including second factor, suspension, approval and address restrictions.

#### Comments

- **FR-022**: When commenting is on for the article's host and the reader is signed in and allowed to comment, a Markdown comment box MUST appear under the comments with "Commenting as" and their username. A site setting MUST set the minimum trust level (default 0), and this MUST be enforced on submission as well as in display.
- **FR-023**: A comment MUST be accepted only if its topic is an article of the host that signed the reader in, commenting is on for that host, and the reader's account can read the topic. The topic named by the page MUST NOT be trusted without this check.
- **FR-024**: A host reader MUST NOT need the category's reply permission to comment on that host's articles. This is the only rule waived. All others MUST apply, including closed, archived and deleted topics, slow mode, silencing, suspension, post length, rate limits, spam checks, watched words and approval queues.
- **FR-025**: After an accepted comment the embed MUST show the updated list, including the new comment, in one step. That response MUST follow the same visibility rules as FR-028 to FR-032.
- **FR-026**: Readers MUST be able to edit and delete their own comments on the host's articles from the embed, within the time limits and rules that apply on the forum, while commenting is on. They MUST NOT be able to change anyone else's.
- **FR-027**: The embed MUST NOT offer uploads, reactions, likes, poll voting or nested replies. Comments MUST be shown in post order.

#### Who sees which comments

- **FR-028**: Comments on a restricted article MUST be shown only to readers whose forum account can read the category at the time of loading. Being a signed-in host reader MUST NOT by itself give access.
- **FR-029**: Everyone else MUST see only the comment count and the "Members can join this conversation" teaser.
- **FR-030**: The count and teaser MUST be given only for topics that are a host's article. For any other topic the reader cannot see, the response MUST be the same as for a topic that does not exist. Private messages and deleted topics MUST never give a count.
- **FR-031**: Any response that depends on who the reader is, or contains restricted comments, MUST NOT be stored for or served to anyone else, in either direction: visitors never get a reader's version and readers never get a stale visitor version in place of their own.
- **FR-032**: Changes to a reader's group membership MUST take effect the next time they load an article.
- **FR-033**: Visitor views MUST keep the one-minute shared copy used today, so that visitor traffic to an article causes about one preparation per minute per variant regardless of audience size. Signed-in readers of unrestricted articles SHOULD reuse shared content wherever it is identical for everyone.

#### Host teams and the host page

- **FR-034**: Admins MUST be able to name, change and remove one group as a host's team. One group may be the team of several hosts. The system MUST refuse built-in automatic groups and groups anyone can join without approval, and MUST prevent a group from being opened to free joining while it is a host team.
- **FR-035**: Only current members of a host's team and admins may view the host page, read its data or use its actions. Creating or deleting a host, changing its address rules, naming its team and approving intranet access MUST remain admin-only. Every request MUST be checked, not just the page's visibility.
- **FR-036**: The host page MUST let them generate or rotate the sign-in key, turn commenting on or off, set the sign-in address, feed address and category, tick **Intranet host** where approved, and see the feed status and reports.
- **FR-037**: A sign-in key MUST be generated by the system, be unguessable, be shown only once, be protected in storage, and never appear in any later page, response, export or log.
- **FR-038**: Normal rotation MUST keep the previous key valid for 1 hour and let readers already signed in to an open embed continue until their token expires. An immediate-revoke option MUST end the previous key and all of the host's embed sign-ins at once.
- **FR-039**: Changing or removing a host's team MUST revoke the host's keys and embed sign-ins, since the former team knew the key. The admin MUST be told this before saving. When someone leaves the team, the host page MUST remind remaining members to rotate the key.
- **FR-040**: The categories a team member can choose MUST be those where the team's group may create topics, whatever that person's own rights are. The rule MUST be checked on saving. An admin may choose any category. A change MUST affect only new articles.

#### Host team moderation

- **FR-041**: Team members MUST be able to hide and delete comments, close, pin within the category and unlist topics, and handle flags and comments awaiting approval, for their host's articles only and only where they can read the topic. This MUST follow the article when its category changes. It MUST work without any other moderation feature being turned on.
- **FR-042**: Being on a host team MUST NOT give moderation rights, review items, or sight of deleted or hidden content for any topic that is not the host's article, including others in the same category. Choosing a category MUST NOT change anyone's rights over that category. Moderation rights granted separately by admins MUST be left untouched.
- **FR-043**: No page, review item, notification, report, export or response available to someone because they are on a host team may include a member's email address, IP address or other non-public account data.

#### Reporting

- **FR-044**: The host page MUST show comments per article and active commenters for the last 30 days, and totals for comments, commenters, readers signed in and the share of readers who continued to the forum.
- **FR-045**: The commenter list MUST contain exactly these columns: username, name (if the site shows names), avatar address, the reader's id on this host (only if linked through this host), `comments_count` and `last_commented_at`. It MUST count only visible comments on this host's articles in the chosen period. Member-supplied text MUST NOT be able to run as a formula when the file is opened in a spreadsheet.

#### Article feed

- **FR-046**: The system MUST check each host's feed at a site-wide interval (default 15 minutes, minimum 5) and accept RSS 2.0, Atom 1.0 and sitemaps with modification dates, up to 5 MB, taking at most 100 new entries per check.
- **FR-047**: The system MUST create a topic for each new entry and update the first post of changed ones, only when the entry's address, and its final address after redirects, is an article of that same host.
- **FR-048**: Articles imported from feeds MUST be credited to the host's configured author or the site's default embed author. An article's content MUST NOT be able to choose another forum account as author. Imported content MUST NOT be able to run active content in a forum reader's browser.
- **FR-049**: The host page MUST show the last check's time, response status, number of entries and first 2,000 characters as inert plain text, visible only to the host's team and admins. When a fetch was blocked for safety, it MUST say so and MUST NOT include any of the response or details of the internal network.
- **FR-050**: By default, everything fetched for a host (feeds, articles, images, avatars, redirects) MUST be limited to public internet addresses, checked at every step of the fetch.
- **FR-051**: A host MUST be able to reach internal addresses only when an admin has approved specific internal host names for it and **Intranet host** is ticked. The exception MUST cover only those names, for that host's fetches, including after redirects. Addresses used by the forum server itself and by its infrastructure's metadata services MUST stay blocked. Whoever operates a hosted platform MUST be able to make this approval unavailable to its sites.

#### Records and rollout

- **FR-052**: The staff action log MUST record team changes, intranet approvals, key generation, rotation and revocation, host setting changes (with the changed fields) and commenter list downloads, each with who did it and for which host. Secrets, including any embedded in addresses, MUST be left out.
- **FR-053**: Moderation by host teams MUST appear in the staff action log and review history like any moderator's actions.
- **FR-054**: At general availability, admins of sites with at least one host MUST see a notice pointing to the host team setting.
- **FR-055**: All new text MUST be translatable, and the comment box and host page MUST be usable by keyboard and screen reader.

### Key Entities

- **Host**: An embeddable host as today (address rules, category, default author, tags). Adds its team, sign-in key and previous key with expiry, commenting on/off, sign-in address, feed address, intranet approval and choice, and the last feed result.
- **Host team**: An ordinary group named by an admin. Belongs to zero or more hosts; a host has at most one.
- **Reader link**: Connects one reader id on one host to one forum account. Records whether the account was created by the link and whether its owner has confirmed it. Unique per host and reader id.
- **Embed sign-in**: A temporary record that a reader is signed in to one host's embed. Ends with the token, or sooner if revoked.
- **Forum hand-off**: A single-use, short-lived permission to sign one account in to the forum at one topic.
- **Article**: The existing connection between an article's address and its topic. Belongs to the one host its address matches.
- **Commenter list**: A per-host, per-period download with the columns in FR-045.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On design-partner sites, at least 8% of readers signed in to the embed post a comment, compared with 3.1% of **Continue discussion** clickers today.
- **SC-002**: A linked reader can go from opening an article to seeing their comment published without leaving the page or meeting any sign-up, sign-in or cookie prompt, in the current versions of Chrome, Safari and Firefox with default privacy settings.
- **SC-003**: 95% of comment views are prepared in under 300 ms, for visitors and signed-in readers alike.
- **SC-004**: At 40,000 visitor views per minute of one article, visitor views cause no more preparations per minute than the same article causes today.
- **SC-005**: No reader with an existing forum account ends up with a second one because of the embed when the emails match.
- **SC-006**: In testing across all view orders and roles, no restricted comment, commenter or topic content is shown to anyone who cannot read the category.
- **SC-007**: In testing, someone holding a host's key and nothing else cannot act as, read as or sign in as an existing member who has not confirmed that host, or as any staff member.
- **SC-008**: In testing, a host team member cannot moderate, or see review items for, any topic outside their host's articles, and finds no email or IP address in anything available to them through the team.
- **SC-009**: A team member new to the host page can generate a key, turn on commenting and set a feed in under 10 minutes without an admin, once the host and team exist.
- **SC-010**: 95% of new articles in a working feed are open for comments within 20 minutes of being listed, at the default check interval.
- **SC-011**: Support tickets about embedding fall by 50% in the two quarters after general availability, compared with the two quarters before.

## Assumptions

### Deviations from the PRD

These change something the PRD states. They need sign-off from the product lead, the engineering lead and the embedding maintainer before the beta.

| # | PRD says | This specification says | Why |
|---|---|---|---|
| D1 | A matching email links to the existing account automatically (PRD FR-2) | The owner confirms once first (FR-010); staff accounts are excluded (FR-011) | Host teams hold the signing key and most are not staff. With automatic linking, anyone with a key could name any member's email, including an admin's, and become them. Flow A is unchanged after the first visit |
| D2 | A new account's email is treated as confirmed (PRD FR-2) | It is unconfirmed until the owner confirms it to the forum (FR-009). Commenting works at once; the first **Open full discussion** asks for confirmation | The forum adds people to groups by confirmed email domain, so a key holder could claim an address and gain access to restricted categories |
| D3 | The embed request logs the reader in, and the new tab finds the cookie set (PRD §7.3) | A single-use hand-off is completed in the new tab itself (FR-019 to FR-021) | Browsers that block third-party cookies drop or isolate a cookie set from inside the embed, so the PRD's design fails in the cases it was written for |
| D4 | The host team becomes a moderation group of the host's category (PRD §7.4) | Rights cover only the host's articles, wherever they are (FR-041, FR-042) | Teams choose their own category, so they could make themselves moderators of any category they can post in. It would also remove their rights over older articles after a move, and depends on a setting that is off by default |
| D5 | The commenter list has the admin user export's columns (PRD FR-19) | Public profile, the host's own reader id and activity only (FR-045) | The admin export includes email and IP addresses, which G5 and Meridian's data protection officer rule out. The reader id serves the stated purpose of matching to a CRM |
| D6 | Host teams tick **Intranet host** and address checks are switched off (PRD FR-17, §7.5) | An admin first approves specific internal names, and only those are reachable (FR-051) | Otherwise any team member could make the forum fetch from its private network and read the result in the feed status. This adds one admin step when the host is created |
| D7 | A comment is posted to the topic the page names, bypassing permission checks (PRD §7.3) | The topic must be the host's article and readable by the reader; only the category reply permission is waived (FR-023, FR-024) | Otherwise a reader could post to any topic, private ones included, and get its comments back in the response |
| D8 | The comment page keeps its existing one-minute shared copy (PRD §7.2) | Only visitor views are shared (FR-031, FR-033) | Shared copies today do not distinguish readers by token, so a member's view of a restricted article could be served to visitors |
| D9 | Feed entries are accepted if they match any embeddable host (PRD §7.5) | They must match the same host (FR-047) | PRD FR-15 says "belongs to the host". Otherwise one team could create or rewrite another host's articles |
| D10 | The avatar follows the token whenever it changes (PRD FR-3) | It never replaces an existing member's or a member-chosen avatar (FR-015) | G2 promises the same avatar in the embed and on the forum |

### Decisions on the PRD's open questions

1. **Rotation and current sign-ins**: they run until the token expires, as the PRD leans. An immediate-revoke option covers leaked keys (FR-038).
2. **Name on moderation notices**: "the moderators". Partners were split, and this matches today's notices and does not expose individual desks.
3. **Backfilling older articles from paginated feeds**: not in v1.
4. **WordPress**: the WP Discourse plugin is maintained elsewhere. Its checkbox and packaging are outside this specification. The token format and the Node, PHP and Python examples are part of this feature's documentation.

### Other assumptions

- PRD §9.1 limits tokens to 24 hours while §11 allows a maximum of 168. The site setting governs, with a default of 24.
- Embed accounts are created on first token use, as the PRD says, rather than at first comment, so that a host's systems can add new subscribers to groups before they comment. Large hosts may therefore create many accounts at launch; planning must size for this and set suitable default limits for FR-017.
- An unconfirmed embed account that an admin or the host's trusted integration adds to a group can read that group's restricted articles on its own host's embed. The host is trusted to identify its own readers for its own articles, and for nothing else.
- Telling a reader to confirm an existing account lets a key holder infer that an email is registered. This is accepted because creating a second account is ruled out. It is limited by FR-017, and the username is not shown until the link is confirmed.
- Host readers may be asked to confirm once per host. A member linked through one Meridian desk confirms again for another, because each desk has its own key and team.
- When several hosts' address rules match an article, the existing matching order decides, and the same choice is used everywhere.
- On sites that require login to read, visitors see what they see today, and accepted readers can use the embed under these rules.
- Moderators who are not admins do not get access to host pages, following the PRD's permissions table.
- The existing full-app embed and its sign-in flow are unchanged. This feature applies to the standard comments embed.
- Existing visit-triggered article import continues for hosts without a feed.

### Dependencies

- Each host site must be able to sign tokens on its server and must have verified its readers' email addresses.
- The forum must be able to send email for link confirmation. Members who are signed in to the forum can confirm without it.
- The project constitution is still an unfilled template, so it adds no constraints. The repository's contributor guide applies during planning.

### Out of scope

- Reactions, likes and polls in the embed, uploads, nested replies, per-host themes beyond the existing class name option, and chat embeds.
- Changes to how groups, badges or trust levels work, other than FR-034's restriction on host team groups.
